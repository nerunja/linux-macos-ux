// rofi add-on: one row in the search window with the answer to a sum or a conversion. lib/answer.py does the working out;
// LMUX_ANSWER says where it is. Enter copies the answer, or starts a timer with LMUX_TIMER. Build it with answers/install.sh.
#include <gmodule.h>
#include <string.h>
#include <rofi/helper.h>
#include <rofi/mode.h>
#include <rofi/mode-private.h>

G_MODULE_EXPORT Mode mode;
static GMutex lock;
static char *asked, *value, *shown;

static void ask(const char *text) {
    g_clear_pointer(&value, g_free);
    g_clear_pointer(&shown, g_free);
    const char *script = g_getenv("LMUX_ANSWER");
    if (!script || (!strpbrk(text, "0123456789") && !strstr(text, "pi"))) return;
    char *argv[] = {"/usr/bin/python3", "-I", "-S", (char *)script, (char *)text, NULL}, *out = NULL;
    if (g_spawn_sync(NULL, argv, NULL, G_SPAWN_STDERR_TO_DEV_NULL, NULL, NULL, &out, NULL, NULL, NULL) && out) {
        char **lines = g_strsplit(out, "\n", 3);
        if (lines[0] && lines[1] && *lines[0]) {
            value = g_strdup(lines[0]);
            shown = g_strdup(lines[1]);
        }
        g_strfreev(lines);
    }
    g_free(out);
}

// Add-ons are not told what was typed, only given one pattern per word: undo the escaping and join them.
static char *typed(rofi_int_matcher **tokens) {
    GString *s = g_string_new(NULL);
    for (int i = 0; tokens[i]; i++) {
        if (i) g_string_append_c(s, ' ');
        if (tokens[i]->invert) g_string_append_c(s, '-');
        for (const char *p = g_regex_get_pattern(tokens[i]->regex); *p; p++) {
            if (*p == '\\' && p[1]) p++;
            g_string_append_c(s, *p);
        }
    }
    return g_string_free(s, FALSE);
}

static int match(const Mode *sw, rofi_int_matcher **tokens, unsigned int index) {
    if (!tokens) return TRUE;
    char *text = typed(tokens);
    g_mutex_lock(&lock);
    if (g_strcmp0(text, asked)) {
        g_free(asked);
        asked = g_strdup(text);
        ask(text);
    }
    int found = value != NULL;
    g_mutex_unlock(&lock);
    g_free(text);
    return found;
}

static char *display(const Mode *sw, unsigned int line, int *state, GList **attributes, int get_entry) {
    return get_entry ? g_strdup(value ? shown : "Type a sum, a conversion or a timer, such as 18% of 2450 or 10 min tea") : NULL;
}
static char *completion(const Mode *sw, unsigned int line) { return g_strdup(value ? asked : ""); } // as typed, so it sorts first

static ModeMode result(Mode *sw, int retv, char **input, unsigned int line) {
    if (retv & MENU_CANCEL) return MODE_EXIT;
    if (!(retv & MENU_OK) || !value) return RELOAD_DIALOG;
    if (g_str_has_prefix(value, "timer:")) { // timer:WHEN:NAME
        char **t = g_strsplit(value, ":", 3), *run[] = {(char *)g_getenv("LMUX_TIMER"), "--start", t[1], t[2], NULL};
        if (run[0]) g_spawn_async(NULL, run, NULL, G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL, NULL, NULL, NULL, NULL);
        g_strfreev(t);
        return MODE_EXIT;
    }
    char *argv[] = {"sh", "-c", "printf %s \"$1\" | xclip -selection clipboard", "sh", value, NULL};
    g_spawn_async(NULL, argv, NULL, G_SPAWN_SEARCH_PATH | G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL, NULL, NULL, NULL, NULL);
    return MODE_EXIT;
}

static int start(Mode *sw) { return TRUE; }
static unsigned int count(const Mode *sw) { return 1; }
static void stop(Mode *sw) {}

G_MODULE_EXPORT Mode mode = {
    .abi_version = ABI_VERSION, .name = "answers", .cfg_name_key = "display-answers", ._init = start, ._destroy = stop,
    ._get_num_entries = count, ._result = result, ._token_match = match, ._get_display_value = display, ._get_completion = completion,
    .type = MODE_TYPE_SWITCHER,
};

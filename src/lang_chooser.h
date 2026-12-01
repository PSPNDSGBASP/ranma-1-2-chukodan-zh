/*
 * lang_chooser.h - language picker for the localized dumps of this port.
 *
 * The port ships three localized ROMs (Traditional Chinese, Simplified
 * Chinese, Cantonese). The player picks one before the game starts; the
 * choice is remembered next to the executable so the game starts directly
 * next time.
 *
 * Returns a malloc'd absolute path to the chosen ROM, or NULL when the
 * caller should let the framework resolve the ROM the usual way (no
 * localized ROMs found, a ROM was already named on the command line, or
 * the platform has no picker).
 */
#ifndef RANMA_LANG_CHOOSER_H
#define RANMA_LANG_CHOOSER_H

char *ranma_choose_language_rom(int argc, char **argv);

#endif /* RANMA_LANG_CHOOSER_H */

/* надписите: български при българска система, иначе английски */
#pragma once
#include <locale.h>
#include <langinfo.h>
#include <string.h>
static inline int fox_bg(void) { const char *l = setlocale(LC_MESSAGES, NULL); return l && strncmp(l, "bg", 2) == 0; }
#define FX(b, e) (fox_bg() ? (b) : (e))
/* първият ден от седмицата, както го смята GTK: 0 = неделя, 1 = понеделник … */
static inline int fox_week_start(void) {
  union { unsigned int word; char *string; } li;
  int fw = nl_langinfo(_NL_TIME_FIRST_WEEKDAY)[0], ws;
  li.string = nl_langinfo(_NL_TIME_WEEK_1STDAY);
  ws = li.word == 19971201 ? 1 : 0;
  return (ws + fw - 1) % 7;
}

/* Replay keys against a single Squirrel engine session. One TSV row per step. */
#include <dlfcn.h>
#include <rime_api.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <time.h>

static void replay(RimeApi *api, RimeSessionId session, const char *step, int interactive) {
  if (strncmp(step, "Keys=", 5) == 0) {
    if (!api->simulate_key_sequence(session, step + 5)) {
      fprintf(stderr, "Invalid key sequence: %s\n", step + 5);
      exit(1);
    }
  } else if (strncmp(step, "AsciiMode=", 10) == 0) {
    int ascii_mode = api->get_option(session, "ascii_mode");
    if (!!ascii_mode != atoi(step + 10)) {
      fprintf(stderr, "%s: ascii_mode is %d\n", step, ascii_mode);
      exit(1);
    }
  } else if (strncmp(step, "Highlight=", 10) == 0) {
    RIME_STRUCT(RimeContext, frame);
    if (!api->get_context(session, &frame)) exit(1);
    int index = frame.menu.page_no * frame.menu.page_size + frame.menu.highlighted_candidate_index;
    if (!frame.menu.num_candidates || index + 1 != atoi(step + 10)) {
      fprintf(stderr, "%s: highlighted candidate %d\n", step, index + 1);
      exit(1);
    }
    api->free_context(&frame);
  } else if (strncmp(step, "PickAny=", 8) == 0) {
    RimeCandidateListIterator it = {0};
    int index = -1;
    if (api->candidate_list_begin(session, &it)) {
      while (api->candidate_list_next(&it) && it.index < 192) {
        if (strcmp(it.candidate.text, step + 8) == 0) {
          index = it.index;
          break;
        }
      }
      api->candidate_list_end(&it);
    }
    if (index < 0 || !api->select_candidate(session, index)) {
      fprintf(stderr, "Cannot select candidate: %s\n", step + 8);
      exit(1);
    }
  } else if (strncmp(step, "Pick=", 5) == 0) {
    RIME_STRUCT(RimeContext, page);
    int selection = -1;
    if (api->get_context(session, &page)) {
      for (int i = 0; i < page.menu.num_candidates; ++i) {
        if (strcmp(page.menu.candidates[i].text, step + 5) == 0) {
          selection = i;
          break;
        }
      }
      api->free_context(&page);
    }
    if (selection >= 0 && selection < 9) api->process_key(session, '1' + selection, 0);
  } else if (strcmp(step, "Clear") == 0) {
    api->clear_composition(session);
  } else if (strcmp(step, "BackSpace") == 0) {
    api->process_key(session, 0xff08, 0);
  } else if (strcmp(step, "Space") == 0) {
    api->process_key(session, ' ', 0);
  } else if (strcmp(step, "Return") == 0 || strcmp(step, "KP_Enter") == 0) {
    const char *input = api->get_input(session);
    int composing = input && *input;
    int key = strcmp(step, "Return") == 0 ? 0xff0d : 0xff8d;
    if (api->process_key(session, key, 0) && !composing) {
      fprintf(stderr, "%s was consumed with no composition\n", step);
      exit(1);
    }
  } else if (strcmp(step, "Tab") == 0) {
    api->process_key(session, 0xff09, 0);
  } else if (strcmp(step, "Shift+6") == 0) {
    /* Squirrel passes the shifted printable character and the Shift mask. */
    api->process_key(session, '^', 1);
  } else if (strcmp(step, "Control+period") == 0) {
    api->process_key(session, '.', 1 << 2);
  } else {
    for (const unsigned char *key = (const unsigned char *)step; *key; ++key) {
      struct timespec begin, end;
      clock_gettime(CLOCK_MONOTONIC, &begin);
      api->process_key(session, *key, 0);
      if (getenv("PINKANA_TIMING")) {
        RIME_STRUCT(RimeContext, frame);
        if (api->get_context(session, &frame)) api->free_context(&frame);
        clock_gettime(CLOCK_MONOTONIC, &end);
        fprintf(stderr, "key_ms %.3f\n", (end.tv_sec - begin.tv_sec) * 1000.0
                + (end.tv_nsec - begin.tv_nsec) / 1000000.0);
      }
    }
  }
  RIME_STRUCT(RimeCommit, commit);
  RIME_STRUCT(RimeContext, context);
  const char *raw = api->get_input(session);
  if (interactive) printf("%s  ", raw ? raw : "");
  else printf("%s\t%s\t", step, raw ? raw : "");
  if (api->get_commit(session, &commit)) {
    if (interactive) fputs("上屏 ", stdout);
    fputs(commit.text, stdout);
    api->free_commit(&commit);
  }
  if (api->get_context(session, &context)) {
    for (int i = 0; i < context.menu.num_candidates; ++i) {
      if (interactive) printf("  %d. %s", i + 1, context.menu.candidates[i].text);
      else printf("\t%s", context.menu.candidates[i].text);
    }
    api->free_context(&context);
  }
  putchar('\n');
}

int main(int argc, char **argv) {
  if (argc < 4) {
    fputs("usage: probe SHARED USER LUA_PLUGIN [STEP...]\n", stderr);
    return 2;
  }
  if (!dlopen(argv[3], RTLD_NOW | RTLD_GLOBAL)) {
    fprintf(stderr, "%s\n", dlerror());
    return 1;
  }
  RimeApi *api = rime_get_api();
  RIME_STRUCT(RimeTraits, traits);
  const char *modules[] = {"default", "lua", NULL};
  traits.modules = modules;
  traits.app_name = "rime.pinkana";
  traits.log_dir = "";
  traits.min_log_level = 2;
  traits.shared_data_dir = argv[1];
  traits.user_data_dir = argv[2];
  api->setup(&traits);
  api->initialize(&traits);
  RimeSessionId session = api->create_session();
  int result = 1;
  if (session && api->select_schema(session, "rime_ice_japanese")) {
    if (argc == 4) {
      puts("输入字母后回车查看候选，输入 Space 确认首选、数字选词、BackSpace 退格、Clear 清空。Ctrl-D 退出。");
      char line[1024];
      while (fgets(line, sizeof(line), stdin)) {
        line[strcspn(line, "\r\n")] = 0;
        replay(api, session, line, 1);
      }
    }
    for (int i = 4; i < argc; ++i) replay(api, session, argv[i], 0);
    result = 0;
  }
  if (session) api->destroy_session(session);
  api->finalize();
  return result;
}

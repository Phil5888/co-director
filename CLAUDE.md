# Working on the co-director package

These rules are for changing the package itself. A film gets its own rules from `template/CLAUDE.md`.

1. **Everything in the package is English.** Film documents follow `FILM_LANGUAGE` of the film; file names, column names, IDs, status
   markers and tool messages stay English.
2. **General only.** Nothing about one particular film, no names of people, no private paths.
3. **Process and style stay apart.** `docs/`, `tools/`, `template/` are style-free; anything style-bound goes into `styles/<name>/`.
4. **A name is changed everywhere at once:** commands, options, file names, table columns and keys appear in `tools/film`, the tools, the
   docs, agents, skills and the template. Search before and after.
5. **Check before committing:** `bash -n tools/film`, `python3 -m py_compile` on the changed scripts, then create a trial film in a temporary
   folder (`./film new-project /tmp/trial --short --lang en`) and run `./film doctor` and `./film help` in it.

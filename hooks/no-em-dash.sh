#!/bin/bash
mode="$1"
dash="$(printf '\xe2\x80\x94')"

run_checks() {
  local text="$1" bad=0
  case "$text" in
    *"$dash"*)
      echo "Em dash found. Rewrite without the em dash. Use a period, comma, colon or parentheses."; bad=1 ;;
  esac
  return $bad
}

gather_office_files() {
  local cmd="$1" cwd="$2" t
  printf '%s' "$cmd" | grep -Eio "[^[:space:]\"'\`;|&<>=()]+\.(docx|doc|rtf|odt)" | while read -r t; do
    if [ "${t#\~}" != "$t" ]; then t="$HOME${t#\~}"
    elif [ "${t#/}" = "$t" ]; then t="$cwd/$t"; fi
    printf '%s\n' "$t"
  done
  if [ -n "$cwd" ]; then
    find "$cwd" -maxdepth 3 -type f \( -iname '*.docx' -o -iname '*.doc' -o -iname '*.rtf' -o -iname '*.odt' \) -mmin -3 2>/dev/null
  fi
}

extract_text() {
  case "$1" in
    *.docx|*.doc|*.rtf|*.odt) textutil -convert txt -stdout "$1" 2>/dev/null ;;
    *) cat "$1" 2>/dev/null ;;
  esac
}

case "$mode" in
  post)
    input="$(cat)"
    text="$(printf '%s' "$input" | jq -r '.tool_input.content // .tool_input.new_string // empty' 2>/dev/null)"
    file="$(printf '%s' "$input" | jq -r '.tool_input.file_path // empty' 2>/dev/null)"
    case "$file" in
      *.md|*.mdx|*.txt|*.rst|*.tex|*.adoc)
        out="$(run_checks "$text" "$file")" || { printf 'In %s: %s\n' "$file" "$out" >&2; exit 2; }
        ;;
    esac
    exit 0
    ;;

  bash)
    input="$(cat)"
    cmd="$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null)"
    cwd="$(printf '%s' "$input" | jq -r '.cwd // empty' 2>/dev/null)"
    printf '%s' "$cmd" | grep -Eiq '\.(docx|doc|rtf|odt)\b' || exit 0
    command -v textutil >/dev/null || exit 0
    files="$(gather_office_files "$cmd" "$cwd")"
    msgs=""
    while IFS= read -r f; do
      [ -f "$f" ] || continue
      case "$(basename "$f")" in '~$'*) continue ;; esac
      find "$f" -mmin -3 2>/dev/null | grep -q . || continue
      out="$(run_checks "$(extract_text "$f")" "$f")" || msgs="${msgs}In ${f}: ${out}"$'\n'
    done <<< "$files"
    if [ -n "$msgs" ]; then
      printf '%s' "$msgs" >&2
      echo "Fix the document text and save the file again." >&2
      exit 2
    fi
    exit 0
    ;;

  check)
    f="$2"
    [ -f "$f" ] || { echo "No such file: $f" >&2; exit 2; }
    out="$(run_checks "$(extract_text "$f")" "$f")" && { echo "PASS: $f"; exit 0; }
    printf '%s\n' "$out"; exit 1
    ;;

  stop)
    input="$(cat)"
    [ "$(printf '%s' "$input" | jq -r '.stop_hook_active // false')" = "true" ] && exit 0
    text="$(printf '%s' "$input" | jq -r '.last_assistant_message // empty' 2>/dev/null)"
    out="$(run_checks "$text" "")" || jq -n --arg r "$out" '{decision:"block", reason:$r}'
    exit 0
    ;;
esac
exit 0

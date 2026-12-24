typeset -g _seal_cert_dir="${${(%):-%N}:A:h}/certs"

_seal_contexts() {
  local cert
  for cert in "$_seal_cert_dir"/*.pem(N.); do
    [[ ! -L "$cert" ]] && print -r -- "${cert:t:r}"
  done
}

seal() {
  emulate -L zsh
  local target cert temp input output
  if [[ "${1:-}" == --list && $# -eq 1 ]]; then
    _seal_contexts
    return
  fi
  if (( $# == 3 )) && [[ "$2" == --replace ]]; then
    target=$1
    input=$3
    [[ "$input" == /* ]] || input="./$input"
    if [[ ! -f "$input" || -L "$input" || "$input" != *.(yaml|yml) ]]; then
      print -u2 -- 'Specify a regular YAML file for --replace.'
      return 2
    fi
    output="$input"
    if [[ "${input%.*}" != *-sealed-secret ]]; then
      output="${input%.*}-sealed-secret.${input##*.}"
    fi
  elif (( $# > 1 )) || [[ -t 0 ]]; then
    print -u2 -- 'Usage: seal [context] < input.yaml [> output.yaml]'
    print -u2 -- '       seal context --replace input.yaml'
    print -u2 -- '       seal --list'
    return 2
  elif (( $# == 1 )); then
    target=$1
  else
    target=$(_seal_contexts | fzf --no-multi --prompt='Seal for > ') || return
  fi

  if [[ -z "$target" || "$target" == *[^a-zA-Z0-9_-]* ]]; then
    print -u2 -- "Invalid seal context: $target"
    return 2
  fi
  cert="$_seal_cert_dir/$target.pem"
  if [[ ! -f "$cert" || -L "$cert" ]]; then
    print -u2 -- "Unknown seal context: $target. Run seal --list."
    return 2
  fi
  if ! openssl x509 -in "$cert" -noout -checkend 0 >/dev/null; then
    print -u2 -- "Certificate for $target is expired or invalid."
    return 1
  fi
  if [[ -n "$input" ]]; then
    (
      umask 077
      temp=$(mktemp "${output}.XXXXXXXX") || exit
      trap 'rm -f -- "$temp"' EXIT
      kubeseal --cert "$cert" --format yaml < "$input" > "$temp" || exit
      if [[ "$input" == "$output" ]]; then
        mv -f -- "$temp" "$output" || exit
      else
        ln -- "$temp" "$output" || exit
        rm -- "$input" || exit
      fi
      print -r -- "SealedSecret written to $output"
    )
    return
  fi

  if [[ ! -t 1 ]]; then
    kubeseal --cert "$cert" --format yaml
    return
  fi

  if [[ -e sealed.yaml || -L sealed.yaml ]]; then
    print -u2 -- 'sealed.yaml already exists. Redirect stdout to choose another file.'
    return 1
  fi

  (
    umask 077
    temp=$(mktemp ./sealed.yaml.XXXXXXXX) || exit
    trap 'rm -f -- "$temp"' EXIT
    kubeseal --cert "$cert" --format yaml > "$temp" || exit
    ln -- "$temp" ./sealed.yaml || exit
    print -r -- 'SealedSecret written to sealed.yaml'
  )
}

_seal_completion() {
  local -a contexts
  contexts=("${(@f)$(_seal_contexts)}")
  case $CURRENT in
    2) compadd -- --list "${contexts[@]}" ;;
    3) compadd -- --replace ;;
    4) [[ "${words[3]}" == --replace ]] && _files -g '*.(yaml|yml)' ;;
  esac
}

compdef _seal_completion seal

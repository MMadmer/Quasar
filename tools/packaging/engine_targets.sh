# tools/packaging/engine_targets.sh - the engine targets a configured build tree has (sourced, POSIX sh).
#
#   targets=$(engine_targets <cmake> <build dir>)
#   "$cmake" --build "$build" --target $targets ...
#
# Prints "quasar quasar_kq" when the tree has the quasar_kq target (libquasar_kq.so, the K-quant prompt kernels of a build with
# llama.cpp's MMQ, -DQUASAR_MMQ=ON) and "quasar" when it has not (QUASAR_MMQ=OFF, the default). The build tree is asked
# (a dry run of quasar_kq), not the configure line: whether quasar_kq exists also depends on QUASAR_MMQ_KQUANTS and on defaults
# the line need not name. Any other failure of the dry run stops the build instead of leaving the library out.
engine_targets() {
  if _et_probe=$("$1" --build "$2" --target quasar_kq -- -n 2>&1); then
    echo "quasar quasar_kq"
    return 0
  fi
  case "$_et_probe" in
    *"unknown target 'quasar_kq'"*|*"No rule to make target"*quasar_kq*) echo "quasar" ;;
    *) printf '%s\n' "$_et_probe" >&2
       echo "engine_targets.sh: cannot tell whether the build tree $2 has the quasar_kq target" >&2
       return 1 ;;
  esac
}

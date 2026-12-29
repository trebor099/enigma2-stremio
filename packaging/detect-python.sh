# Sourced by the installer and IPK preinst. POSIX / BusyBox shell.
detect_enigma_python() {
    runtime=""
    for pid in $(pidof enigma2 2>/dev/null || true); do
        maps="/proc/$pid/maps"
        [ -r "$maps" ] || continue
        if grep -q 'libpython2\.7' "$maps"; then runtime=2; fi
        if grep -q 'libpython3\.' "$maps"; then
            [ "$runtime" != 2 ] || return 1
            runtime=3
        fi
    done
    if [ -z "$runtime" ] && command -v ldd >/dev/null 2>&1 && command -v enigma2 >/dev/null 2>&1; then
        libs=$(ldd "$(command -v enigma2)" 2>/dev/null || true)
        case "$libs" in
            *libpython2.7*) runtime=2 ;;
            *libpython3.*) runtime=3 ;;
        esac
    fi
    # Fallback only when exactly one major is installed; never guess with both.
    if [ -z "$runtime" ]; then
        have2=0; have3=0
        for exe in python2.7 python2 python python3; do
            command -v "$exe" >/dev/null 2>&1 || continue
            major=$("$exe" -c 'import sys; print(sys.version_info[0])' 2>/dev/null) || continue
            case "$major" in 2) have2=1 ;; 3) have3=1 ;; esac
        done
        case "$have2$have3" in 10) runtime=2 ;; 01) runtime=3 ;; *) return 1 ;; esac
    fi
    for exe in python3 python2.7 python2 python; do
        command -v "$exe" >/dev/null 2>&1 || continue
        if "$exe" -c 'import sys; v=sys.version_info; sys.exit(0 if v[0]==int(sys.argv[1]) and (v >= (2,7,9) if v[0]==2 else v >= (3,8)) else 1)' "$runtime" 2>/dev/null; then
            printf '%s\n' "$runtime"
            return 0
        fi
    done
    return 1
}

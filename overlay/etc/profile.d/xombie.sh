# Xombie OS shell haunting
case $- in *i*) ;; *) return 0 2>/dev/null ;; esac
__xombie_ps1() {
    PS1='\[\e[1;32m\]\u\[\e[0;32m\]@\h\[\e[0m\]:\[\e[36m\]\w\[\e[0m\] \[\e[1;31m\]RIP\[\e[0m\]> '
}
case ";${PROMPT_COMMAND:-};" in *";__xombie_ps1;"*) ;; *) PROMPT_COMMAND="__xombie_ps1${PROMPT_COMMAND:+;$PROMPT_COMMAND}" ;; esac
alias haunt='fastfetch'
graveyard() { sudo -n /usr/sbin/xombie-desktop theme "$@" && echo "haunt theme: $(cat /var/lib/xombie/theme)"; }

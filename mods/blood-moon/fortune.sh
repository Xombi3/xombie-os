#!/bin/sh
# Blood Moon example tile: a random line from the grave.
set -- "The dead remember every password you forgot." \
       "Back up your files. The graveyard is full of people who didn't." \
       "A full battery is the best weapon in the apocalypse." \
       "Something is scanning for Bluetooth. It might be you." \
       "The moon is red tonight. Stay on your own Wi-Fi." \
       "Every reboot is a small resurrection."
n=$(( $(od -An -N2 -tu2 /dev/urandom) % $# + 1 ))
eval "line=\${$n}"
printf '\n\n   \033[1;31m%s\033[0m\n\n' "$line"

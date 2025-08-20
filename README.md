Requires:
<pre>xbindkeys xdotool x11-utils libnotify-bin python3 </pre>
can install with apt

first run
<pre>xbindkeys --defaults > ~/.xbindkeysrc</pre>

to  init the config file for xbindkeys

Use
<pre>xbindkeys -k</pre>
to interactively find the code for the key you want to assign to

edit the .xbindkeysrc to have the correct codes and paths for what you want to achieve

To start xbindkeys just run "xbindkeys" in the shell

Before using make sure to
<pre>chmod +x /path/to/mark.py && chmod +x /path/to/jump.py</pre>

current bookmarks are stored to:
~/.local/share/windowmarks.json

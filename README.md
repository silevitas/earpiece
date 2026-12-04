<<<<<<< HEAD
# earpiece
See what your Mac bleeps
=======
# Earpiece
## Log the sounds your Mac makes.

The premise is very simple: I kept hearing notification sounds from my Mac as I worked, and couldn't figure out what was making those sounds (it was Xcode building in the background). 

This is a Python script, that when running will log all of the sounds triggered by macOS to the folder of your choice. The default is ~/Library/logs/Earpiece/sounds.jsonl. 


### Running

Couldn't be simpler:

`python earpiece.py`

It'll show what it sees in realtime while it saves its output to the log file. You can stop it with a standard ctrl+C.

| Command                          |                                    |
|:---------------------------------|:-----------------------------------|
| `earpiece.py run`                | stream and log (foreground)        |
| `earpiece.py report [--hours N]` | summarize logged sounds by process |
| `earpiece.py tail`               | follow the JSONL log               |
| `earpiece.py install`            | install + start a launchAgent      |
| `earpiece.py uninstall`          | stop + remove the LaunchAgent      |
    

### Configuration

All hardcoded into the script but is simple to change. You’ll find it near the top.

### Limitations

Notification sounds will be triggered by "Notification Center" and it won't be clear what program triggered the sound underneath.

### License

MIT License 
>>>>>>> d84567d (Initial commit)

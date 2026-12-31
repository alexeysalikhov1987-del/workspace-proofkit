---
name: wpk-media
description: Inspect, transcode and validate authorized audio and video in a Linux workspace.
---
# Process local media

Inspect streams with ffprobe -v error -show_streams -show_format -of json FILE. Use ffmpeg -nostdin -n with a new output and validate with ffmpeg -v error -xerror -i FILE -f null -. Check duration, dimensions and audio. For the media profile use HyperFrames with one worker. For the montage profile inspect $WPK/refs/openmontage and its remotion-composer directory. Use yt-dlp only for permitted sources, with --ignore-config --no-remote-components --no-playlist --no-overwrites. Keep cookies and paid services out of the workflow.

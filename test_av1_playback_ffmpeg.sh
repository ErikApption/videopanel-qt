#!/bin/sh
AV1_FILE=/data/Videos/RwIXHBZaNw0-Misty_Autumn_Morni.mp4
#gst-launch-1.0 playbin uri=file:///$AV1_FILE video-sink="waylandsink"
#gst-launch-1.0 filesrc location=/path/to/av1/$AV1_FILE ! parsebin ! rkmppav1dec ! waylandsink
ffmpeg -i $AV1_FILE -f null -

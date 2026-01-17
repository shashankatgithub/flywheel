#!/bin/bash
ffmpeg -y -framerate 6 \
  -i engine/frames/frame_%03d.png \
  -c:v libx264 \
  -pix_fmt yuv420p \
  engine/video/output.mp4
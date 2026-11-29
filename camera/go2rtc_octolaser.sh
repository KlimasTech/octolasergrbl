#!/bin/sh
# OctoLaser: go2rtc na kamerze (podglad wideo w przegladarce, bez bramki).
# API :1984 (bez logowania, tylko LAN), zrodlo = h264grabber (jak w natywnym trybie go2rtc yi-hack),
# RTSP :554 pozostaje przy rtsp_server_yi (go2rtc nie wystawia wlasnego RTSP/WebRTC).
# Petla pilnuje restartu po ewentualnym padzie go2rtc.
YI=/tmp/sd/yi-cam
MODEL=$(cat $YI/model_suffix)
cat > /tmp/go2rtc_octolaser.yaml <<EOF
api:
  listen: ":1984"
  origin: "*"
rtsp:
  listen: ""
webrtc:
  listen: ""
streams:
  cam:
    - exec:$YI/bin/h264grabber -m $MODEL -r low#backchannel=0
  cam_hd:
    - exec:$YI/bin/h264grabber -m $MODEL -r high#backchannel=0
log:
  level: warn
EOF
while true; do
  $YI/bin/go2rtc -config /tmp/go2rtc_octolaser.yaml > /dev/null 2>&1
  sleep 2
done

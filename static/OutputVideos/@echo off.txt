@echo off
for %%i in (*.mp4) do (
    echo Converting %%i ...
    ffmpeg -i "%%i" -vcodec libx264 -acodec aac "converted_%%i"
)
pause
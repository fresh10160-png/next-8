# chip.sh NAME MS KEYS
cd ./joakimeriksson__fm1-emu; mkdir -p /tmp/n8c; F=$(ls -t ../app/build/*.fwsc | head -1)
FM1_STRICT=1 FM1_BENCH_KEYS="$3" FM1_BENCH_PANEL=/tmp/n8c/$1.ppm FM1_BENCH_WAV=/tmp/n8c/$1.raw timeout 580 ./target/release/fm1-live --fwsc $F --mhz 360 --usb --bench $2 2>&1 | grep -vE "icache|loop skip|panel at"
python3 -c "
from PIL import Image
Image.open('/tmp/n8c/$1.ppm').crop((352,24,868,540)).save('/tmp/n8c/$1.png')"

# Source from arm-none-eabi-gdb after attaching on an isolated bench.
# Requires the BUILD_CAPTURE ELF and a halted target. Never writes device memory.
if ep_status == 960 && ep_count == 960 && ep_adc_faults == 0 && ep_gaps == 0
  dump binary memory ear-capture.bin &ep_capture[0][0] ((unsigned char*)&ep_capture)+sizeof(ep_capture)
  printf "Saved 960 four-channel frames to ear-capture.bin\n"
else
  printf "Capture incomplete. count=%u, status=%d, gaps=%u, faults=%u\n", ep_count, ep_status, ep_gaps, ep_adc_faults
end

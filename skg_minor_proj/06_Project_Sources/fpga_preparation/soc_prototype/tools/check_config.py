#!/usr/bin/env python3
"""Check fixed board constants, decoder/index sizes, linker/ELF and RAM image."""
import re
import struct
from common import *
c=json.loads((ROOT/'config.json').read_text())
assert c['ram_base']==0 and c['ram_bytes']==0x40000 and c['reset_entry']==0x80
assert c['stack_bytes']==0x20000 and c['clock_hz']==25000000 and c['uart_baud']==115200
regions=[(0,c['ram_bytes'])]+[(c[k],c[k]+(c['ntt_window_bytes'] if k=='ntt_base' else 0x1000))
                            for k in ['gpio_base','uart_base','ntt_base']]
assert all(b<=d or e<=a for i,(a,b) in enumerate(regions) for d,e in regions[i+1:])
header=(ROOT/'sw/board.h').read_text()
for name,k in [('BOARD_GPIO','gpio_base'),('BOARD_UART_TX','uart_base'),('BOARD_NTT','ntt_base')]:
    value=re.search(r'#define '+name+r' (0x[0-9a-fA-F]+)u',header).group(1)
    assert int(value,16)==c[k],name
soc=(ROOT/'rtl/ibex_ntt_soc.sv').read_text()
assert '[0:65535]' in soc and 'instr_addr[17:2]' in soc and 'data_addr[17:2]' in soc
assert "data_addr[31:18] == 14'b0" in soc and "data_addr[31:12] == 20'h80002" in soc
assert '.ClockHz(25_000_000)' in soc
top=(ROOT/'rtl/prototype_arty_top.sv').read_text()
assert '.CLKFBOUT_MULT_F (8.0)' in top and '.CLKOUT0_DIVIDE_F (32.0)' in top
link=(ROOT/'sw/link.ld').read_text()
assert 'ORIGIN = 0, LENGTH = 0x40000' in link and '__stack_top = 0x40000' in link
assert '__stack_bottom = 0x20000' in link
checked=[]
for report in (ROOT/'build').glob('*/build_report.json'):
    data=json.loads(report.read_text());folder=report.parent
    assert data['config']==c
    raw=(folder/'program.elf').read_bytes()
    assert raw[:6]==b'\x7fELF\x01\x01' and struct.unpack_from('<I',raw,24)[0]==0x80
    assert len((folder/'program.mem').read_text().split())==c['ram_bytes']//4
    assert hashlib.sha256(raw).hexdigest()==data['elf_sha256']
    assert hashlib.sha256((folder/'program.mem').read_bytes()).hexdigest()==data['mem_sha256']
    checked.append(folder.name)
print('PASS configuration/memory map and firmware images:',', '.join(checked))

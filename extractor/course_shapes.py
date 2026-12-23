"""Route 1 shape addresses and measured flags for stagepack.py.

The keys are retail bank 0D map entries. Inventory and replay method in
docs/ROUTE-1-DATA.md. Each group combines drawing bits 0x68 with bit 0
for removal behind the camera only when all sampled births agreed.
The player extracts the actual headers and collision lists from the ROM.
"""

GROUPS = {
    0xD1E9: {
        0x00: (
            "ACA1 ACD9 B289 B34D B369 BE20 C5C8 C5E4 C600 C61C D748 DD14 DD30 DD68"
        ),
        0x01: (
            "ACBD ACF5 AE99 B2A5 B2C1 B587 BB10 BB2C BDE8 BF70 BF8C BFA8 BFC4 BFE0 C018 "
            "C034 C050 C0DC C0F8 C130 C168 C1A0 C1D8 C478 C494 C4B0 C504 C574 C590 C5AC C638 "
            "C6E0 C6FC C718 C7C0 C8BC C8D8 CAEC D198 D1B4 D1D0 D1EC D208 D224 D240 D630 "
            "D668 D6BC D95C D994 D9B0 D9E8 DA04 DA3C DA74 DA90 DAAC DB1C DB8C DCDC DDBC "
            "DDD8 DE2C E254 E270 E5D4"
        ),
        0x08: (
            "BABC BE04 C328 C360 D2CC D2E8 D320 D33C DB70"
        ),
        0x09: (
            "B8BF C45C DCC0 E36C E4D8"
        ),
        0x20: (
            "AD65 AEED B219"
        ),
        0x21: (
            "ADD5 AE29 AFE9 B075 B091 B0AD B101 B11D B139 B155"
        ),
    },
    0xD4AC: {
        0x00: (
            "ACA1 B289 B34D B369 BE20 C884 E6EC"
        ),
        0x01: (
            "ACBD ACD9 ACF5 AD11 B2A5 B2C1 B3A1 B587 BC0C BC28 BCEC C478 C494 C504 C53C CC04 CC58 CD54 "
            "CDA8 CE34 D400 D908 DA90 DF28 E708 E740 E75C E778 E794"
        ),
        0x08: (
            "B3F5 B411 B42D BE04 CDC4 D320 D33C E388"
        ),
        0x09: (
            "B8BF BBF0 BC44 E4D8"
        ),
        0x20: (
            "AD9D AEED B021 B219"
        ),
        0x21: (
            "ADD5 ADF1 B075 B091 B0AD B101 B11D B139 B155"
        ),
    },
    0xD528: {
        0x00: (
            "ACA1 B289 B34D B369 BE04 C494 D748 DD68"
        ),
        0x01: (
            "AE99 B2A5 B2C1 B4DA B80D BDCC BE20 C478 C7A4 C92C D454 D8B4 D908 DD4C DE48 "
            "DE64 DE80 DE9C DEB8 DED4 DEF0 DF0C DF98"
        ),
        0x08: (
            "BABC C328 D2CC D320 D33C E36C E660"
        ),
        0x09: (
            "B587 B8BF C45C DBC4 E4D8"
        ),
        0x20: (
            "AD65 B219"
        ),
        0x21: (
            "ADD5 B075 B091 B0AD B101 B11D B139"
        ),
    },
    0xD5A5: {
        0x00: (
            "ACA1 ACD9 B289 B34D B866 BE20 BF8C C788 C7A4 D0B8 D0D4 D0F0 D10C D144 D160 "
            "DCDC"
        ),
        0x01: (
            "AC4D AC85 ACBD ACF5 AE99 B2A5 B2C1 B3A1 B449 B4FB B533 B54F BC98 BCB4 BCD0 "
            "BE04 C0A4 C0C0 C0F8 C114 C14C C1BC C360 C478 C494 C638 C814 C830 C92C CAEC "
            "D010 D02C D048 D064 D128 D454 D668 D6A0 D828 D844 D860 D8B4 D908 DBE0 DBFC "
            "DD4C DF98 E040 E778"
        ),
        0x08: (
            "BABC C7F8 D320 D33C E388"
        ),
        0x09: (
            "B8BF"
        ),
        0x20: (
            "B219"
        ),
        0x21: (
            "ADD5 AEED B075 B091 B0AD B11D B139 B155"
        ),
        0x49: (
            "D924"
        ),
    },
}


def course_shapes(entry):
    bank, address = entry
    groups = GROUPS.get(address, {}) if bank == 0x0D else {}
    return {int(shape, 16): flags for flags, ids in groups.items() for shape in ids.split()}

"""Build the 24-character roster from the fitted base and local assets."""

from pathlib import Path
import struct, hashlib, sys
from build import checksum

d = bytearray(Path(sys.argv[1]).read_bytes())
assert (
    hashlib.sha256(d).hexdigest()
    == "76f996e0e0c4d8fdefaeec931a901a003c9eea0995a6efadb18d1d496280f4ad"
)
fn = {
    k: int(v, 16)
    for k, v in (l.split() for l in Path("offsets.txt").read_text().splitlines())
}


def put(i, *v):
    struct.pack_into(">" + str(len(v)) + "I", d, i, *v)


def copy(file, start, limit):
    b = Path(file + ".bin").read_bytes()
    assert len(b) <= limit
    d[start : start + len(b)] = b


assert not any(d[0xAA0000:0xAAF000])
copy("robot", 0xAA0000, 0xF000)
copy("ice", 0xAA0400, 0x1C00)
put(0xAA00A0, 0x0A000000, 0x0A000000)
assert not any(Path("live.bin").read_bytes()[0x1000:0x1018]), "poll overlaps controller mailbox"
assert not any(d[0xBB0000:0xC10000])
copy("silk",0xBF0000,0x10000)
copy("silkcode",0xC00000,0x3000)
copy("armycode",0xC03000,0x3000)
copy("armyart",0xC06000,0x9000)
assert not any(d[0xC20000:0xC2E000])
copy("army",0xC20000,0xE000)
import shoulder_fit
shoulder_fit.fit(memoryview(d)[0xC20000:0xC2E000])
copy("ride",0xBB0000,0x3F00)
copy("cruiser",0xBB4000,0x1C000)
copy("wing",0xBD0000,0x10000)
copy("surf",0xBE0000,0x8000)
copy("stunt",0xBE8000,0x1000)
copy("kart",0xBE9000,0x7000)
copy("live", 0x974000, 0x2E00)
put(0x975000, 0x4A324750, 0, 0, 0)
copy("attack", 0xA00000, 0x3000)
copy("bros", 0xA10000, 0x4000)
assert not any(d[0xA26800:0xA34000])
copy("braids",0xA26800,0xD800)
assert not any(d[0xCE0000:0xCEE000])
copy("shadow",0xCE0000,0xE000)
pack = Path("hero.bin").read_bytes()
assert 0x5800 <= len(pack) <= 0xB000 and pack[:4] == bytes.fromhex("1d000000")
d[0xA16C00:0xA16E00] = pack[:512]
d[0xA16A00:0xA16C00] = pack[512:1024]
data = pack[1024:]
d[0xA45400:0xA4A400] = data[:0x5000]
d[0xA4A800 : 0xA45400 + len(data)] = data[0x5400:]
put(0xA16C04, 0x3AC0)
copy("flight", 0xA1C100, 0x3F00)
copy("hoop", 0xA80000, 0x4000)
import jersey
jersey.install(d)

# The basketball player's second forearm ends with the right fist.
# Translate in wrist coordinates, then undo the player's 1/4 model scale.
base = 0xA16600
geo = d[base : base + 0x17C]
assert geo[0xC0:0xCC] == bytes.fromhex("1301006a00000000805ebbc8")
assert geo[-4:] == bytes.fromhex("03000000")
root = struct.pack(">II", 0x18000000, fn["palmRoot"])
grip = struct.pack(
    ">11I",
    0x04000000,
    0x110000A8,
    0,
    0x04000000,
    0x1D000000,
    0x40000,
    0x04000000,
    0x18000000,
    fn["palmBall"],
    0x05000000,
    0x05000000,
) + struct.pack(">I", 0x05000000)
# Keep a single top-level scale node for the roster switch.
geo = geo[:12] + root + geo[12:0xCC] + grip + geo[0xCC:]
assert len(geo) <= 512 and not any(d[base + 0x17C : base + len(geo)])
d[base : base + len(geo)] = geo
for i in range(2):
    put(0x1299B0 + 108 * i, 0x0E00001A, fn["select" + str(i + 1)])
put(
    0xA16030,
    0x02010000,
    0x571100,
    0x02010000,
    0x610800,
    0x02010000,
    0x610A00,
    0x02010000,
    0x610C00,
    0x02010000,
    0x650000,
    0x02010000,
    0x62D000,
    0x02010000, 0x7A0000,
    0x02010000,0x7C2000,0x02010000,0x7C2200,
    0x02010000,0x7C2400,0x02010000,0x7C2600,
    0x02010000,0x718500,0x02010000,0x720300,
    0x02010000,0x720300,0x02010000,0x720300,
    0x02010000,0x581080,0x02010000,0x581090,
    0x02010000,0x5B6800,
    0x05000000,
    0x03000000,
)
assert not any(d[0xAB0000:0xAE0000])
copy("trio", 0xAB0000, 0x1D000)
import honey
honey.fit(memoryview(d)[0xAB0000:0xACD000])
copy("aqua", 0xACD000, 0x10000)
copy("bolts", 0xADD000, 0x1000)
import trio_voice

trio_voice.install(d)
import servo
servo.install(d)
d[0xADE280:0xADE2C0] = d[0xADE000:0xADE040]
if Path("reef_voice.bin").exists():
    import reef_voice
    reef_voice.install(d, Path("reef_voice.bin").read_bytes())
import sonar
sonar.install(d)
if Path("heavy.bin").exists():
    import heavy_voice
    heavy_voice.install(d)
import silk_voice
silk_voice.install(d)
d[0xADE300:0xADE580]=d[0xADE000:0xADE040]*10
assert not any(d[0xcb0000:0xcbf000])
copy("kids",0xcb0000,0xa000)
copy("items",0xcba000,0x4400)
import bow
assert not any(d[0xc30000:0xcb0000])
bow.install(d)
copy("wintercode",0xc69000,0x6000)
copy("winterart",0xc70000,0x3d000)
for site, name in [
    (0x3674, "poll"),
    (0x57A7C, "step"),
    (0x84798, "collidePlayers"),
    (0x16130, "hitTarget"),
    (0xA7344, "puzzleCount"),
    (0xADFAC, "redCount"),
    (0xAE234, "puzzleCount"),
    (0xB2C00, "puzzleCount"),
    (0x9EBC0, "faces"),
    (0x9E694, "health"),
    (0x9E6D4, "lifeDigits"),
    (0x9EC34, "right"),
]:
    put(site, 0xC000000 | ((fn[name] >> 2) & 0x3FFFFFF))
assert not any(d[0xB60000:0xB80000])
copy("tide", 0xB60000, 0x8000)
copy("barrier", 0xB68000, 0x6000)
copy("reef", 0xB70000, 0x10000)


def hook(site, target, symbol):
    off = site - 0x80245000
    assert struct.unpack_from(">I", d, off)[0] == 0x0C000000 | (
        (target >> 2) & 0x3FFFFFF
    ), hex(site)
    put(off, 0x0C000000 | ((fn[symbol] >> 2) & 0x3FFFFFF))


# Close the two exposed lower edges, bow and transom with a shared
# double-sided keel. Keep the 24 original per-rider hull lists intact.
def seal_craft():
    base=0xc70000
    def ptr(p):
        return base+(struct.unpack_from(">I",d,p)[0]&0xffffff)-0x720000
    def recolor(index,paint):
        p=ptr(base+4*index)
        while d[p]!=0xb8:
            if d[p]==4:
                src=ptr(p+4)
                for k in range(src,src+(d[p+1]>>4)*16+16,16):
                    r,g,b=d[k+12:k+15]
                    if index==24 and r<180:continue
                    if index not in (10,24) and b>r and b>g and b<100:continue
                    gain=max(r,g,b)/210
                    d[k+12:k+15]=bytes(min(255,round(v*gain)) for v in paint)
            p+=8
    for i,rgb in [(9,(250,253,255)),(10,(26,28,33)),(14,(255,115,8)),(24,(36,39,45))]:
        recolor(i,rgb)
    points=[(22,40,-114),(16,40,70),(19,86,158),(40,60,-114),
            (36,86,-92),(25,60,-114),(0,34,-114),(0,34,70)]
    points+= [(-x,y,z) for x,y,z in points[:6]]
    faces=[(0,1,7,6),(8,6,7,9),(1,2,7),(9,7,10),(2,10,7),
           (0,6,8,13,5),(3,11,12,4),(3,5,0),(11,8,13)]
    start=0x75c900
    p=base+start-0x720000
    assert not any(d[p:base+0x3d000])
    for x,y,z in points:
        c=12 if y<40 else 22 if y<60 else 32
        struct.pack_into('>hhhHhhBBBB',d,p,x,y,z,0,0,0,c,c+2,c+6,255)
        p+=16
    old=struct.unpack_from(">I",d,base+96)[0]
    put(base+96,0x80720000+p-base)
    put(p,0xb6000000,0x23000,0xfcffffff,0xfffe793c,0x04d000e0,start)
    p+=24
    for face in faces:
        for j in range(2,len(face)):
            put(p,0xbf000000,10*((face[0]<<16)|(face[j-1]<<8)|face[j]))
            p+=8
    put(p,0x06010000,old)
    assert p+8<=base+0x3d000
seal_craft()

# Fork the native voice event dispatcher for the playable boss. Reuse
# existing sound IDs in the base game, leaving every other router intact.
assert not any(d[0x977530:0x977560])
put(0x1648c,0x081f9d4c)
put(0x977530,0x240a0014,0x150afff2,0,0x00044402,0x3108003f,
    0x3c09807e,0x01284821,0x91287560,0x35085000,0x00084400,
    0x08096d33,0x35048081)
assert not any(d[0x977560:0x9775a0])
d[0x977560:0x9775a0]=bytes(6 if k in (10,11,16,20,21,32,35) else
    0x38 if k in (2,3,4,12,17,18,34) else 8 if k in (6,13,14,15,22,24,27,28,29) else 5
    for k in range(64))

if Path("squadvoice.bin").exists():
    import squad_voice
    squad_voice.install(d)
import shadow_voice
shadow_voice.install(d)
if Path("babyvoice.bin").exists():
    import baby_voice
    baby_voice.install(d)
if Path("liavoice.bin").exists():
    import lia_voice
    lia_voice.install(d)
if Path("adultvoice.bin").exists():
    import adult_voice
    adult_voice.install(d)
if Path("jetvoice.bin").exists():
    import jet_pack
    jet_pack.install(d)
import toddler_voice
toddler_voice.install(d)
import little
little.install(d)
import battlefield
battlefield.install(d)
import grounds
grounds.install(d)

# Keep the ordinary native exit warp. The castle has no course score table.
for site,word in [(0x802dcb00,0x19e0000a),(0x802dcb0c,0x10200007),
                  (0x802dcb74,0),(0x802496f0,0x15200014)]:
    off=site-0x80245000
    if word:
        assert struct.unpack_from(">I",d,off)[0]==word
    put(off,0)
hook(0x802f9694,0x802f9054,"roofActor")
hook(0x802f96a4,0x802f8f08,"roofActor")
hook(0x802dcb50,0x802db760,"pauseTitle")
hook(0x8027B92C, 0x80278AB8, "renderLink")
hook(0x8027D998, 0x8027DEA8, "character")
hook(0x8027E0B0, 0x8027DA84, "nativeGrip")
hook(0x80270938, 0x80378800, "swimStep")
hook(0x8026C624, 0x802509B8, "breachAnim")
for addr in (
    0x8027C1E8,
    0x8027C30C,
    0x8027C424,
    0x8027C544,
    0x8027C6EC,
    0x8027C768,
    0x8027C81C,
    0x8027C8D4,
    0x8027CA34,
    0x8027CEE4,
):
    hook(addr, 0x8027B904, "material")
d[16:24] = checksum(d)
Path(sys.argv[2]).write_bytes(d)
print(hashlib.sha256(d).hexdigest())

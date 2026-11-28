"""정렬 + v1(jarsigner) + v2 서명. 사용법: KS=키스토어 PW=비번 ALIAS=별칭 python3 pack_sign.py out.apk unsigned.apk"""
import struct, subprocess, sys, zipfile, hashlib, os
from cryptography.hazmat.primitives.serialization import pkcs12, Encoding, PublicFormat
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes
OUT, SRC = sys.argv[1], sys.argv[2]
KS, PW, ALIAS = os.environ['KS'], os.environ['PW'], os.environ['ALIAS']
def write_aligned(dst, entries):
    with zipfile.ZipFile(dst, 'w') as z:
        for name, data, stored in entries:
            zi = zipfile.ZipInfo(name, date_time=(1981, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED
            if stored:
                off = z.fp.tell() + 30 + len(name.encode())
                padn = (-(off + 4)) % 4
                zi.extra = struct.pack('<HH', 0xD935, padn) + b'\0' * padn
            z.writestr(zi, data)
isst = lambda n: n == 'resources.arsc' or n.endswith('.png')
z = zipfile.ZipFile(SRC)
unsigned = OUT + '.unsigned'
write_aligned(unsigned, [(i.filename, z.read(i.filename), isst(i.filename)) for i in z.infolist() if not i.filename.startswith('META-INF/')])
v1 = OUT + '.v1'
subprocess.run(['jarsigner', '-keystore', KS, '-storepass', PW, '-keypass', PW, '-digestalg', 'SHA-256', '-sigalg', 'SHA256withRSA',
                '-signedjar', v1, unsigned, ALIAS], check=True, capture_output=True)
src = zipfile.ZipFile(v1); aligned = OUT + '.aligned'
write_aligned(aligned, [(i.filename, src.read(i.filename), isst(i.filename)) for i in src.infolist()])
apk = open(aligned, 'rb').read(); eocd = apk.rfind(b'PK\x05\x06')
cd_size, cd_off = struct.unpack_from('<II', apk, eocd + 12)
sec1, sec3, sec4 = apk[:cd_off], apk[cd_off:eocd], bytearray(apk[eocd:])
def chunks_digest(parts):
    ds = []
    for p in parts:
        for i in range(0, len(p), 1 << 20):
            c = p[i:i + (1 << 20)]; ds.append(hashlib.sha256(b'\xa5' + struct.pack('<I', len(c)) + c).digest())
    return hashlib.sha256(b'\x5a' + struct.pack('<I', len(ds)) + b''.join(ds)).digest()
digest = chunks_digest([sec1, sec3, bytes(sec4)])
key, cert, _ = pkcs12.load_key_and_certificates(open(KS, 'rb').read(), PW.encode())
cert_der = cert.public_bytes(Encoding.DER); pub_der = key.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)
ALG = 0x0103; lp = lambda b: struct.pack('<I', len(b)) + b
signed_data = lp(lp(struct.pack('<I', ALG) + lp(digest))) + lp(lp(cert_der)) + lp(b'')
sig = key.sign(signed_data, padding.PKCS1v15(), hashes.SHA256())
signer = lp(signed_data) + lp(lp(struct.pack('<I', ALG) + lp(sig))) + lp(pub_der)
v2 = lp(lp(signer)); pair = struct.pack('<Q', 4 + len(v2)) + struct.pack('<I', 0x7109871a) + v2
bs = len(pair) + 8 + 16; block = struct.pack('<Q', bs) + pair + struct.pack('<Q', bs) + b'APK Sig Block 42'
struct.pack_into('<I', sec4, 16, cd_off + len(block))
open(OUT, 'wb').write(sec1 + block + sec3 + bytes(sec4))
for f in (unsigned, v1, aligned): os.remove(f)
print('built', OUT, os.path.getsize(OUT), 'bytes')

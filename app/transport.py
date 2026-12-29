"""TLS terminates in the LAN listener. Only loopback uses plain HTTP."""
import datetime as dt
import ipaddress
import ssl
import threading
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import ec
from access import atomic

_lock = threading.Lock()


def context(folder, ip):
    with _lock:
        folder = Path(folder)
        folder.mkdir(exist_ok=True, parents=True)
        path = folder / (str(ipaddress.IPv4Address(ip))+".pem")
        now = dt.datetime.now(dt.timezone.utc)
        addr = x509.IPAddress(ipaddress.ip_address(ip))
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        try:
            cert = x509.load_pem_x509_certificate(path.read_bytes())
            if cert.not_valid_after_utc <= now+dt.timedelta(days=2) or addr not in cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value:
                raise ValueError()
            ctx.load_cert_chain(path)
        except (FileNotFoundError, ssl.SSLError, ValueError, x509.ExtensionNotFound):
            key = ec.generate_private_key(ec.SECP256R1())
            name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "PawDeck")])
            cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
                    .public_key(key.public_key()).serial_number(x509.random_serial_number())
                    .not_valid_before(now-dt.timedelta(minutes=5)).not_valid_after(now+dt.timedelta(days=365))
                    .add_extension(x509.SubjectAlternativeName([addr]), critical=False)
                    .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
                    .add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
                    .sign(key,hashes.SHA256()))
            atomic(path,cert.public_bytes(ser.Encoding.PEM)+key.private_bytes(
                ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.NoEncryption()))
            ctx.load_cert_chain(path)
        return ctx,cert.fingerprint(hashes.SHA256()).hex(":").upper()

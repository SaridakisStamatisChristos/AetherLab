"""Qualification-only Python socket guard. Not an OS network sandbox."""
import os
import socket
if os.environ.get("AETHERLAB_OFFLINE")=="1":
    import ipaddress
    def allowed(host):
        if host is None or host=="localhost":return True
        try:return ipaddress.ip_address(host.split("%")[0]).is_loopback
        except (ValueError,AttributeError):return False
    def check(sock,address):
        if sock.family in (socket.AF_INET,socket.AF_INET6) and not allowed(address[0]):
            raise OSError("qualification guard: non-loopback network denied")
    connect=socket.socket.connect;connect_ex=socket.socket.connect_ex;bind=socket.socket.bind;getaddrinfo=socket.getaddrinfo
    def guarded_connect(self,address):
        check(self,address);return connect(self,address)
    def guarded_connect_ex(self,address):
        check(self,address);return connect_ex(self,address)
    def guarded_bind(self,address):
        check(self,address);return bind(self,address)
    def guarded_getaddrinfo(host,*args,**kwargs):
        if not allowed(host):raise OSError("qualification guard: external DNS denied")
        return getaddrinfo(host,*args,**kwargs)
    socket.socket.connect=guarded_connect
    socket.socket.connect_ex=guarded_connect_ex
    socket.socket.bind=guarded_bind
    socket.getaddrinfo=guarded_getaddrinfo

"""Two-tone Always On ring, rendered at native resolution for Qt and macOS."""
from PyQt5 import QtCore as C, QtGui as G
from PyQt5.QtCore import Qt


def ring(p, cx, cy, size, active=True, shaded=False):
    p.save()
    p.translate(cx, cy)
    p.scale(size / 48, size / 48)
    p.setRenderHint(G.QPainter.Antialiasing)
    p.setBrush(Qt.NoBrush)
    rect = C.QRectF(-19, -19, 38, 38)
    coat = G.QColor('#35e1bd' if active else '#91aab2')
    if shaded:
        coat = G.QLinearGradient(0, -20, 0, 24)
        coat.setColorAt(0, G.QColor('#62f9d9'))
        coat.setColorAt(.66, G.QColor('#25e1bd'))
        coat.setColorAt(1, G.QColor('#05c5a7'))
    p.setPen(G.QPen(G.QBrush(coat), 10, Qt.SolidLine, Qt.FlatCap))
    p.drawEllipse(rect)
    p.setPen(G.QPen(G.QColor('#bcfff0' if active else '#d7e7eb'), 10, Qt.SolidLine, Qt.FlatCap))
    p.drawArc(rect, 40*16, 105*16)
    p.restore()


def tile(n):
    pm = G.QPixmap(n, n)
    pm.fill(Qt.transparent)
    p = G.QPainter(pm)
    p.setRenderHint(G.QPainter.Antialiasing)
    p.scale(n/1024, n/1024)
    path = G.QPainterPath()
    path.moveTo(512,100)
    for i in range(4):
        t = G.QTransform().translate(512,512).rotate(i*90)
        path.lineTo(t.map(C.QPointF(105,-412)))
        path.cubicTo(t.map(C.QPointF(228,-412)),t.map(C.QPointF(287,-412)),t.map(C.QPointF(347,-351)))
        path.cubicTo(t.map(C.QPointF(412,-286)),t.map(C.QPointF(412,-220)),t.map(C.QPointF(412,-105)))
        path.lineTo(t.map(C.QPointF(412,0)))
    path.closeSubpath()
    p.setPen(Qt.NoPen)
    for i in range(1,9):
        p.setBrush(G.QColor(5,21,32,7))
        p.drawPath(path.translated(0, i*3))
    bg=G.QLinearGradient(295,95,692,950)
    bg.setColorAt(0,G.QColor('#185360'))
    bg.setColorAt(.50,G.QColor('#0a333e'))
    bg.setColorAt(1,G.QColor('#061d29'))
    p.setBrush(bg)
    p.setPen(G.QPen(G.QColor('#103843'), 3))
    p.drawPath(path)
    p.setClipPath(path)
    p.setBrush(Qt.NoBrush)
    p.setPen(G.QPen(G.QColor(219,255,253,48), 12))
    p.drawPath(path)
    p.setPen(G.QPen(G.QColor(0,13,28,45), 122))
    p.drawEllipse(C.QPointF(512,522),222,222)
    ring(p,512,512,560,shaded=True)
    p.end()
    return pm


def install(app):
    icon = G.QIcon()
    for size in (16, 32, 64, 128, 256, 512, 1024):
        icon.addPixmap(tile(size))
    app.setApplicationDisplayName('Always On')
    app.setWindowIcon(icon)

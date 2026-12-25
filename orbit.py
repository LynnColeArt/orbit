"""Orbit — a live Apollonian print for Underpaint Studio."""
import argparse
import cmath
import json
import shutil
import subprocess
import time
from itertools import batched
from pathlib import Path
from typing import NamedTuple


class Circle(NamedTuple):
    bend: float
    moment: complex  # signed curvature times center

    @property
    def center(self):
        return self.moment / self.bend


def reflect(frame, i):
    """Exchange the two solutions tangent to the other three circles."""
    others = frame[:i] + frame[i + 1:]
    return Circle(2 * sum(c.bend for c in others) - frame[i].bend,
                  2 * sum(c.moment for c in others) - frame[i].moment)


def packing(depth, radius, angle):
    # Oriented unit boundary, two diametral disks, and their upper neighbor.
    axis = cmath.rect(1, angle)
    seed = (Circle(-1, 0j), Circle(2, -axis), Circle(2, axis), Circle(3, 2j * axis))
    yield seed[:3]
    yield seed[3:] + (reflect(seed, 3),)
    frontier = [(seed, 3), (seed[:3] + (reflect(seed, 3),), 3)]
    for generation in range(2, depth + 1):
        circles, following = [], []
        for frame, last in frontier:
            for i in range(4):
                if i == last:
                    continue
                c = reflect(frame, i)
                if radius / c.bend < 1.6:
                    continue
                following.append((frame[:i] + (c,) + frame[i + 1:], i))
                circles.append(c)
        if not circles:
            break
        yield circles
        frontier = following


class Studio:
    def __init__(self, process):
        self.process = process
        self.serial = 0
        self.request('initialize', dict(protocolVersion='2024-11-05', capabilities={},
                                        clientInfo=dict(name='Orbit', version='1.0')))
        self.request('notifications/initialized', {}, notify=True)

    def request(self, method, params, notify=False):
        packet = dict(jsonrpc='2.0', method=method, params=params)
        if not notify:
            self.serial += 1
            packet['id'] = self.serial
        print(json.dumps(packet, separators=(',', ':')), file=self.process.stdin, flush=True)
        if notify:
            return
        for line in self.process.stdout:
            reply = json.loads(line)
            if reply.get('id') != self.serial:
                continue
            if 'error' in reply:
                raise RuntimeError(reply['error'])
            return reply['result']
        raise RuntimeError('Underpaint disconnected')

    def call(self, name, /, **args):
        result = self.request('tools/call', dict(name=name, arguments=args))
        body = result['content'][0]['text']
        if result.get('isError'):
            raise RuntimeError(f'{name}: {body}')
        return json.loads(body)


def marks(c, origin, scale):
    z = origin + scale * c.center
    r = scale / abs(c.bend)
    gold = c.bend < 0 or c.center.imag < -0.15
    ink = '#FFCB79' if gold else '#76E8DC'

    def point(p):
        return [round(p.real), round(p.imag)]

    def ring(a, color, width=1):
        d = complex(a, a)
        return dict(tool="ellipse", filled=False, points=[point(z-d), point(z+d)],
                    color=color, diameter=width)

    yield ring(r - 1, ink, 2 if r > 25 else 1)
    if c.bend < 0:
        yield ring(r + 9, '#B58F64')
        yield ring(r + 14, ink)
    elif r > 10:
        yield ring(r * .84, '#886247' if gold else '#286579')
        if r > 24:
            arms = min(55, max(13, round(r / 5)))
            for arm in range(arms):
                phase = arm * 2 * cmath.pi / arms + cmath.phase(c.center)
                points = [point(z + cmath.rect(r * (.09 + .69 * t / 64),
                                               phase + (1 if gold else -1) * t / 32))
                          for t in range(65)]
                yield dict(tool='pencil', diameter=2 if r > 60 else 1, points=points, color=ink, opacity01=.55 + .4 * (arm % 3 == 0))
        yield ring(max(1, r * .055), '#FFF2C7')


def render(studio, args):
    status = studio.call('document_status')
    if status['dirty']:
        raise RuntimeError('Use a fresh, blank window')
    studio.call('canvas_new', width=args.size, height=args.size,
                expected_document_id=status['document_id'], expected_revision=status['revision'])
    status = studio.call('document_status')
    guard = dict(expected_document_id=status['document_id'], expected_revision=status['revision'])

    def edit(name_, **args_):
        receipt = studio.call(name_, **guard, **args_)
        guard['expected_revision'] = receipt['revision']
        return receipt

    n = args.size
    edit('gradient', action='create', name='Midnight', kind='linear',
         x0=0, y0=0, x1=n, y1=n,
         stops=[dict(position=0, color='#071023'), dict(position=.57, color='#102E40'),
                dict(position=1, color='#06091B')])
    scale = .46 * n
    for level, circles in enumerate(packing(args.depth, scale, args.angle)):
        layer = edit('layer', action='create', name=f'Orbit {level:02}')
        strokes = (s for circle in circles for s in marks(circle, complex(n/2, n/2), scale))
        for batch in batched(strokes, 64):
            edit('stroke_batch', strokes=batch, layer_id=layer['layer_id'],
                 brush_id='plain', antialias=True, symmetry=False)
        print(f'Layer {level}: {len(circles)} circles', flush=True)
        time.sleep(args.pause)
    if args.output:
        for tool, ext in [('export', '.png'), ('save', '.underpaint')]:
            studio.call(tool, path=str(args.output.resolve()) + ext, **guard)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', default=shutil.which('underpaint') or
                        str(Path.home() / 'projects/goober/zig-out/bin/underpaint'))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--session', help='ID of a fresh blank Underpaint window')
    mode.add_argument('--headless', action='store_true')
    parser.add_argument('--size', type=int, default=1200)
    parser.add_argument('--angle', type=float, default=-.62, help='rotation in radians')
    parser.add_argument('--depth', type=int, choices=range(1, 17), default=8)
    parser.add_argument('--pause', type=float, default=.3)
    parser.add_argument('--output', type=Path, help='stem for PNG and native project')
    args = parser.parse_args()
    if not 256 <= args.size <= 4096 or args.pause < 0:
        parser.error('size must be 256–4096 and pause nonnegative')
    if args.output and any(Path(str(args.output)+ext).exists() for ext in ['.png', '.underpaint']):
        parser.error('choose an unused output stem')
    flags = ['--session', args.session] if args.session else ([] if args.headless else ['--gui'])
    with subprocess.Popen([args.binary, 'mcp', *flags], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True) as process:
        render(Studio(process), args)
        if not flags or args.session:
            return
        print('Close the studio window when finished.', flush=True)
        process.wait()


if __name__ == '__main__':
    main()

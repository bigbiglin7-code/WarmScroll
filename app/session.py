"""Own the lifetime of the camera worker exclusively from the window."""
from multiprocessing import get_context
from time import monotonic

from vision import run_camera


class Camera:
    def __init__(self, worker=run_camera):
        ctx = get_context('spawn')
        self.stop = ctx.Event()
        self.preview = ctx.Event()
        self.preview.set()
        self.rx, tx = ctx.Pipe(duplex=False)
        self.process = ctx.Process(target=worker, args=(tx, self.stop, self.preview),
                                   daemon=True)
        self.process.start()
        tx.close()
        self.last = monotonic()
        self.loaded = False

    def poll(self):
        now = monotonic()
        message = None
        try:
            for _ in range(12):
                if not self.rx.poll():
                    break
                message = self.rx.recv()
                if message[0] in ('error','opening'):
                    break
                self.loaded = True
                self.last = message[1]
        except (EOFError, OSError):
            return ('error', 'disconnected')
        if message and message[0]=='error':
            return message
        if not self.process.is_alive():
            return ('error', 'disconnected')
        if now-self.last > (4.0 if self.loaded else 20.0):
            return ('error', 'timeout')
        if self.loaded and now-self.last > 0.30:
            return ('stale',)
        return message

    def shutdown(self):
        self.stop.set()
        self.rx.close()
        self.process.join(1.4)
        if self.process.is_alive():
            self.process.terminate()
            self.process.join(1.5)
        self.process.close()

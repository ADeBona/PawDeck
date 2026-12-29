"""One owner per COM apartment. Never enqueue unlimited work behind a stuck driver."""
from concurrent.futures import Future
import itertools
import queue
import threading
import time


class Worker:
    def __init__(self, name, backlog=4, coalesce_only=True):
        self.name = name
        self.lock = threading.Lock()
        self.pending = queue.PriorityQueue(maxsize=backlog)
        self.coalesce_only = coalesce_only
        self.reads = {}
        self.sequence = itertools.count()
        self.thread = None

    def submit(self, fn, *args, key=None, timeout=8):
        with self.lock:
            if key is not None and key in self.reads:
                return self.reads[key]
            if self.pending.full() or (self.coalesce_only and key is not None and not self.pending.empty()):
                raise RuntimeError("Windows is busy. Try again.")
            if self.thread is None:
                self.thread = threading.Thread(target=self._serve, name=self.name, daemon=True)
                self.thread.start()
            future = Future()
            if key is not None:
                self.reads[key] = future
            self.pending.put_nowait((int(key is not None), next(self.sequence), time.monotonic()+timeout, key, future, fn, args))
            return future

    def _serve(self):
        while True:
            _, _, deadline, key, future, fn, args = self.pending.get()
            try:
                if not future.set_running_or_notify_cancel():
                    continue
                if time.monotonic() >= deadline:
                    raise TimeoutError("Request expired.")
                future.set_result(fn(*args))
            except Exception as exc:
                future.set_exception(exc)
            finally:
                if key is not None:
                    with self.lock:
                        self.reads.pop(key,None)
                future = fn = args = None
                self.pending.task_done()

    def call(self, fn, key=None, timeout=8):
        future = self.submit(fn, key=key, timeout=timeout)
        try:
            return future.result(timeout)
        except TimeoutError:
            future.cancel()
            raise RuntimeError("Windows did not respond in time.") from None

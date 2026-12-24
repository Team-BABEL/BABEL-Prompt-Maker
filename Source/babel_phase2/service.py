"""GUI-independent facade for an experimental H3 timeline review session."""
import threading
from .engine import InputError
from .timeline_generation import generate_timeline
from .semantic_review import create_review, view_review, revise_shot, approve_review
from .review_session import save_review, load_review

class ServiceStateError(RuntimeError):
    """Operation cannot run in the current service state."""

class TimelineReviewService:
    """Caller owns server lifetime. Methods are synchronous except status polling."""
    def __init__(self, server, profile_root):
        self._server = server
        self._profile_root = profile_root
        self._review = None
        self._state = 'idle'
        self._last_error = None
        self._lock = threading.RLock()

    def status(self):
        with self._lock:
            return {'generation_status': self._state,
                    'has_session': self._review is not None,
                    'semantic_review': self._review.semantic_review if self._review else None,
                    'error': dict(self._last_error) if self._last_error else None}

    def _ready(self):
        if self._state == 'generating': raise ServiceStateError('generation is in progress')
        if self._review is None: raise ServiceStateError('no review session')

    def generate(self, korean_shots, soundscape, music, mode="T2VA", references=None, duration=None, context_ko=""):
        with self._lock:
            if self._state == 'generating': raise ServiceStateError('generation is in progress')
            self._state = 'generating'; self._last_error = None
        try:
            result = generate_timeline(self._server, self._profile_root, korean_shots, soundscape, music, mode, references, duration, context_ko)
            candidate = create_review(self._profile_root, korean_shots, result)
            view = view_review(self._profile_root, candidate)
        except Exception as exc:
            with self._lock:
                self._state = 'failed'; self._last_error = {'type': type(exc).__name__, 'message': str(exc)}
            raise
        with self._lock:
            self._review = candidate; self._state = 'completed'; self._last_error = None
            return view

    def get_review(self):
        with self._lock:
            self._ready()
            return view_review(self._profile_root, self._review)

    def revise(self, shot_id, english):
        with self._lock:
            self._ready()
            candidate = revise_shot(self._profile_root, self._review, shot_id, english)
            view = view_review(self._profile_root, candidate)
            self._review = candidate
            return view

    def approve(self):
        with self._lock:
            self._ready()
            candidate = approve_review(self._profile_root, self._review)
            view = view_review(self._profile_root, candidate)
            self._review = candidate
            return view

    def save(self, path):
        with self._lock:
            self._ready()
            save_review(path, self._profile_root, self._review)

    def load(self, path):
        with self._lock:
            if self._state == 'generating': raise ServiceStateError('generation is in progress')
            candidate = load_review(path, self._profile_root)
            view = view_review(self._profile_root, candidate)
            self._review = candidate
            self._state = 'idle'; self._last_error = None
            return view

    def export(self):
        with self._lock:
            self._ready()
            if self._review.semantic_review != 'approved': raise ServiceStateError('review must be approved before export')
            return view_review(self._profile_root, self._review)['prompt']

"""Stable server reference shared by the GUI and timeline service."""
from babel_phase2.server import LlamaServer

class ServerSlot:
    def __init__(self,config):self._server=self._make(config)
    @staticmethod
    def _make(config):
        from babel_phase2.cpu_policy import allocate
        decode,prefill = allocate(config.get('cpu',{}))
        return LlamaServer(config['server_path'],config['model_path'],threads=decode,threads_batch=prefill,context=4096,startup_timeout=240,request_timeout=90,host=config['server_host'],port=config['server_port'])
    @property
    def thread_counts(self):return self._server.threads,self._server.threads_batch
    @property
    def process(self):return self._server.process
    @property
    def model(self):return self._server.model
    @property
    def verified_model(self):return self._server.verified_model
    @property
    def context(self):return self._server.context
    @property
    def adapter(self):return self._server.adapter
    def reconfigure(self,config):
        if self.process and self.process.poll() is None:raise RuntimeError('서버를 종료한 후 설정을 저장하세요.')
        self._server=self._make(config)
    def verify_ready(self):return self._server._verify_model()
    def start(self):return self._server.start()
    def close(self):return self._server.close()
    def begin_request(self):return self._server.begin_request()
    def cancel_request(self):return self._server.cancel_request()
    def chat_p2p(self,*args,**kwargs):return self._server.chat_p2p(*args,**kwargs)
    def chat(self,*args,**kwargs):return self._server.chat(*args,**kwargs)

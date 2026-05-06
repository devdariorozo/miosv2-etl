import threading
class PendingLoad:
    def __init__(self , upload, app:str ) -> None:
        self.upload = upload
        self.app = app

    def check_pending_loads(self):
        """ Check if the load of current witch are mark as "en_proceso"
        has running thread, if not mark it as error
        """

        for u in self.upload.objects.filter(state= "en_proceso"):
            try:
                thread_is_running = next(True for th in threading.enumerate() if th.name == "{}_{}".format( self.app ,  u.id) )
            except:
                thread_is_running = False
            
            if not thread_is_running:
                u.state = 'finalizado'
                u.observations = "process terminated unexpectedly"
                u.save()

        return self.upload.objects.filter(state= "en_proceso").values("id","state","created_at")
        

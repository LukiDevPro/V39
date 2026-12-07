from Utils.Reader import BSMessageReader

class ClientHelloMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.major = self.read_int()
        self.minor = self.read_int()
        self.build = self.read_int()
        self.content_hash = self.read_string()

    def process(self):
        # Accept all versions for now - actual version check happens in LoginMessage
        pass
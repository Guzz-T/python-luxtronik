

class FakeScreen:

    num_calls_to_quit = 10
    num_calls = 0

    def __init__(self, buffer_size=None):
       pass

    def write(self, text):
      print(text)

    def get_visible_size(self):
      return 120, 40

    def clear(self):
        pass

    def update(self):
        FakeScreen.num_calls += 1

    def process_keys(self, count):
        return FakeScreen.num_calls >= FakeScreen.num_calls_to_quit

    def reset(self):
        pass

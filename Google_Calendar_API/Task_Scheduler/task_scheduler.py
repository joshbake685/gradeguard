tasks_list = ['R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R',
              'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 'R', 0, 'R', 0, 0, 'R', 0, 0, 0, 'R', 0, 0, 0,
              0, 'R', 'R', 'R', 'R', 0, 0, 0, 0, 0, 'R', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'R', 0, 0, 0, 0, 0, 0, 0,
              0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'R', 'R', 'R', 'R', 'R', 'R', 'R']

class event:
    def __init__(self, position, length):
        self.position = position
        self.length = length


class reserved_event(event):
    def __init__(self, position, length):
        super().__init__(position, length)
        self.event_list = ['R' for i in range(length)]


class study_event(event):
    def __init__(self, position, length):
        super().__init__(position, length)
        self.event_list = ['S' for i in range(length)]

    def expand(self):
        self.length += 1
        self.event_list.append('S')


class break_event(event):
    def __init__(self, position, length):
        super().__init__(position, length)
        self.event_list = ['B' for i in range(length)]

    def expand(self):
        self.length += 1
        self.event_list.append('B')

    def reduce(self):
        self.length -= 1
        self.event_list.pop()


class Gap:
    def __init__(self, start_index, length, ss_length, br_length):
        self.start_index = start_index
        self.length = length
        self.ss_length = ss_length
        self.br_length = br_length

    def schedule(self):
        # Result will be stored in this list
        event_list = []
        cursor = 0
        num_study_sessions = 0
        num_breaks = 0

        ### Exceptionally small gap handling phase ###
        if self.length < self.ss_length[0]:
            # fill with break
            break_ev = break_event(0, self.length)
            break_ev.event_list = ['B' for i in range(self.length)]
            return [break_ev]

        ### Populating phase ###
        else:
            while self.length - cursor >= max(self.br_length, self.ss_length[0]):
                # add study session
                if self.length - cursor >= self.ss_length[0]:
                    # add smallest possible study session
                    event_list.append(study_event(len(event_list), self.ss_length[0]))
                    num_study_sessions += 1
                    cursor += self.ss_length[0]

                # add break
                if self.length - cursor >= self.br_length:
                    # add minimal break
                    event_list.append(break_event(len(event_list), self.br_length))
                    num_breaks += 1
                    cursor += self.br_length

            ### Fill phase ###
            # Calculate room to fill
            excess_count = self.length - cursor
            if type(event_list[-1]).__name__ == 'break_event':
                excess_count += event_list[-1].length

            # Fill existing study sessions by one at a time (first-last)
            full_count = 0
            while excess_count > 0 and full_count < num_study_sessions:
                full_count = 0  # reset count of maxed study sessions
                for event_obj in event_list:
                    if type(event_obj).__name__ == 'study_event' and event_obj.length < self.ss_length[-1]:
                        event_obj.expand()
                        cursor += 1
                        excess_count -= 1
                        # remove break slot at the end, or break event entirely
                        if type(event_list[-1]).__name__ == 'break_event' and excess_count == event_list[-1].length - 1:
                            if event_list[-1].length > 1:
                                event_list[-1].reduce()
                            else:
                                event_list.pop()
                            cursor -= 1
                        if excess_count == 0:
                            break
                    elif type(event_obj).__name__ == 'study_event' and event_obj.length == self.ss_length[-1]:
                        full_count += 1

            excess_count = self.length - cursor

            # Fill existing breaks by one at a time (last-first)
            if not (len(event_list) == 1 and type(event_list[0]).__name__ == 'study_event'):
                while excess_count > 0:
                    for event_obj in event_list[::-1]:
                        if type(event_obj).__name__ == 'break_event':
                            event_obj.expand()
                            cursor += 1
                            excess_count -= 1
                            # remove break slot at the end, or break event entirely
                            if type(event_list[-1]).__name__ == 'break_event' and excess_count == event_list[-1].length - 1:
                                if event_list[-1].length > 1:
                                    event_list[-1].reduce()
                                else:
                                    event_list.pop()
                                cursor -= 1
                            if excess_count == 0:
                                break

        ### Flatten phase ###
        result = []
        for l in event_list:
            result.append(l)

        return result

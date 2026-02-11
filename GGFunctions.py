"""
A list of useful functions for  GradeGuard operations.
"""
import datetime as dt
from tkinter import TclError

import GGClasses


def toggle_tk_state(widget, state):
    try:
        widget.configure(state=state)
    except TclError:
        pass
    finally:
        for child in widget.winfo_children():
            toggle_tk_state(child, state)

# Returns a deliverable's priority based on weight and grade. Ensure that sessions_remaining is never 0!
def get_priority_score(course, deliverable):
    due_date = deliverable.due_date if type(deliverable.due_date) == dt.date else deliverable.due_date.date()
    sessions_remaining = (due_date - dt.datetime.now().date()).days
    if course.grade > 0:
        return (1000 * deliverable.weight) / (course.grade * sessions_remaining)
    else:
        # Treat course as if grade is as low as possible without being 0
        return (1000 * deliverable.weight) / (0.01 * sessions_remaining)


# Converts N-Dimensional list/tuple to 1D list
def flatten(iterable):
    class IterFlattener:
        def __init__(self):
            self.result = []
            self.__recurse_count = 0

        def flatten(self, iterable_item):
            if not self.__recurse_count:
                self.result = []
            self.__recurse_count += 1
            for item in iterable_item:
                if not isinstance(item, (list, tuple)):
                    self.result.append(item)
                else:
                    self.flatten(item)
            self.__recurse_count -= 1

    flattener = IterFlattener()
    flattener.flatten(iterable)
    return flattener.result


# Returns a 2-tuple of ordered lists of each course's list of deliverables, where each list is ordered by weight
def get_priority_ranks(course_list):
    high_priority_list = []
    priority_list = []
    non_priority_list = []

    # Sort each deliverable in each course into each category
    for course in course_list:
        for deliverable in course.incomplete_deliverables:
            start_date = deliverable.due_date - dt.timedelta(days=deliverable.min_start)
            start_date = start_date.date() if isinstance(start_date, dt.datetime) else start_date
            if start_date <= dt.datetime.now().date():
                if deliverable.course.grade < deliverable.course.min_desired_grade:
                    high_priority_list.append(deliverable)
                else:
                    priority_list.append(deliverable)
            else:
                non_priority_list.append(deliverable)
        high_priority_list = sorted(high_priority_list, key=lambda x: (x.course.grade, -x.weight, x.due_date))
        priority_list = sorted(priority_list, key=lambda x: (-x.weight, x.course.grade, x.due_date))
        non_priority_list = sorted(non_priority_list, key=lambda x: (x.due_date, -x.weight, x.course.grade))
    result = (high_priority_list, priority_list, non_priority_list)
    return result

def get_assignment_priority(course_list):
    high_priority_list = []
    priority_list = []

    # Get only deliverables within range
    all_incomplete_deliverables = []
    for course in course_list:
        for deliverable in course.incomplete_deliverables:
            all_incomplete_deliverables

    # Sort each deliverable in each course into each category
    for course in course_list:
        for deliverable in course.incomplete_deliverables:
            if deliverable.course.grade < deliverable.course.min_desired_grade:
                high_priority_list.append(deliverable)
                continue
            priority_list.append(deliverable)

        high_priority_list = sorted(high_priority_list, key=lambda x: (x.course.grade, -x.weight, x.due_date))
        priority_list = sorted(priority_list, key=lambda x: (-x.weight, x.course.grade, x.due_date))
    result = high_priority_list + priority_list
    return result

# Return string that sets window geometry to the center of the screen
def get_geometry_centered(root, win_width, win_height):
    x = (root.winfo_screenwidth() - win_width) // 2
    y = (root.winfo_screenheight() - win_height) // 2
    return f"{win_width}x{win_height}+{x}+{y}"


# Return resized treeview width
def get_treeview_column_width(treeview, column):
    max_width = len(column)
    for item in treeview.get_children():
        value = treeview.set(item, column)
        if len(value) > max_width:
            max_width = len(value)
    return max_width

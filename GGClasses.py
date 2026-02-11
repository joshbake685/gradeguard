"""
GradeGuard course classes.
"""
import datetime as dt
import json
import tkinter as tk
import tkinter.ttk as ttk
import tkinter.messagebox


class Course:
    def __init__(self, name, min_desired_grade=50):
        self.name = name
        self.min_desired_grade = min_desired_grade
        self.course_node = None
        self.incomplete_deliverables = []
        self.completed_deliverables = []
        self.graded_deliverables = []

        self.grade = 0
        self.weight_achieved = 0
        self.weight_achievable = 0

        self.update_grade_info()

    def update_grade_info(self):
        for deliverable in self.graded_deliverables:
            if deliverable.grade is not None:
                self.weight_achieved += (deliverable.grade/100) * deliverable.weight
                self.weight_achievable += deliverable.weight
        if self.weight_achievable != 0:
            self.grade = round((self.weight_achieved / self.weight_achievable) * 100, 1)

    # **Create similar functions to these three for adding/editing/deleting complete and graded deliverables!
    def add_incomplete_deliverable(self, deliverable=None, name='', due_date=None, worth=None, description=''):
        if deliverable is None:
            new_deliverable = Deliverable(self, name=name, due_date=due_date, weight=worth, description=description)
        else:
            new_deliverable = deliverable
        self.incomplete_deliverables.append(new_deliverable)

    def edit_incomplete_deliverable(self, index, changed_deliverable):
        self.incomplete_deliverables[index] = changed_deliverable

    def delete_incomplete_deliverable(self, index):
        self.course_node.deliverables_nodes.pop(index)
        self.incomplete_deliverables.pop(index)

    def add_completed_deliverable(self, deliverable=None, name='', worth=None, description=''):
        if deliverable is None:
            new_deliverable = Deliverable(self, name, worth, description)
        else:
            new_deliverable = deliverable
        self.completed_deliverables.append(new_deliverable)

    def edit_completed_deliverable(self, index, changed_deliverable):
        self.completed_deliverables[index] = changed_deliverable

    def delete_completed_deliverable(self, index):
        self.completed_deliverables.pop(index)

    def add_graded_deliverable(self, deliverable=None, name='', grade=None, worth=None, description=''):
        if deliverable is None:
            new_deliverable = Deliverable(self, name=name, weight=worth, grade=grade, description=description)
        else:
            new_deliverable = deliverable
        self.graded_deliverables.append(new_deliverable)

    def edit_graded_deliverable(self, index, changed_deliverable):
        self.graded_deliverables[index] = changed_deliverable

    def delete_graded_deliverable(self, index):
        self.graded_deliverables.pop(index)


class Deliverable:
    def __init__(self, course, name, weight, description,  due_date=None, grade=None, time_needed=None, min_start=7, due_time=None, required=False):
        self.course = course
        self.name = name
        self.due_date = due_date if isinstance(due_date, dt.date) else due_date.date()
        self.due_time = due_time
        self.weight = weight
        self.grade = grade
        self.time_needed = time_needed
        self.description = description
        self.min_start = min_start
        self.required = required
        self.slots_assigned = 0


class CourseNode(tk.Frame, json.JSONEncoder):
    def __init__(self, controller, parent, course):
        super().__init__(parent)
        self.controller = controller
        self.parent = parent
        self.course = course
        self.open = tk.BooleanVar(self, False)
        self.deliverables_nodes = []

        self.columnconfigure(index=0, weight=2)
        self.columnconfigure(index=1, weight=7)
        self.columnconfigure(index=2, weight=1)
        self.rowconfigure(index=0, weight=0)
        self.rowconfigure(index=1, weight=1)
        self.rowconfigure(index=2, weight=1)

        # Course label and buttons
        self.course_label = ttk.Label(self, text=self.course.name, font='Georgia, 16')
        self.button_frame = tk.Frame(self)
        self.button_frame.grid(column=0, row=1, sticky=tk.NSEW)
        self.edit_button = ttk.Button(self.button_frame, text='Edit course', command=self.create_popup)
        self.delete_button = ttk.Button(self.button_frame, text='Delete course', command=self.delete_self)

        # Stats frame
        self.mid_col_width = self.parent.master.winfo_reqwidth()
        self.stats_frame = tk.Frame(self)
        self.stats_frame.columnconfigure(index=0, weight=0)
        self.stats_frame.rowconfigure(index=0, weight=0)
        self.stats_frame.rowconfigure(index=1, weight=0)
        self.current_grade_label = ttk.Label(self.stats_frame, text="Current grade: " + str(self.course.grade), font='Georgia, 12', anchor='center')
        self.weight_remaining_label = ttk.Label(self.stats_frame, text="Weight remaining: " + str(100 - self.course.weight_achievable),
                                             font='Georgia, 12', anchor='center')
        new_padding = (self.parent.master.winfo_width() - self.bbox(column=0, row=0)[2] - self.bbox(column=2, row=0)[
            2] - self.weight_remaining_label.winfo_reqwidth()) // 2 - 20

        new_padding = 0 if new_padding < 0 else new_padding

        # Dropdown button
        self.arrow_symbol = tk.StringVar(self, u"\u25BC")
        self.open_button = ttk.Button(self, textvariable=self.arrow_symbol, command=self.toggle_open)

        # Deliverables frame
        self.deliverables_frame = tk.Frame(self)

        # Deliverables
        for deliverable in self.course.incomplete_deliverables:
            new_deliverable = DeliverableNode(self.controller, self.deliverables_frame, deliverable)
            self.deliverables_nodes.append(new_deliverable)
        
        for deliverable in self.course.completed_deliverables:
            new_deliverable = DeliverableNode(self.controller, self.deliverables_frame, deliverable)
            self.deliverables_nodes.append(new_deliverable)

        for deliverable in self.course.graded_deliverables:
            new_deliverable = DeliverableNode(self.controller, self.deliverables_frame, deliverable)
            self.deliverables_nodes.append(new_deliverable)

        self.deliverables_nodes.append(AddNewDeliverableNode(self.controller, self.deliverables_frame, self.course))

        # Organize on screen
        self.current_grade_label.grid(column=0, row=0, sticky=tk.NSEW)
        self.update_idletasks()
        self.weight_remaining_label.grid(column=0, row=1, sticky=tk.NSEW)
        self.course_label.grid(column=0, row=0, sticky=tk.W)
        self.stats_frame.grid(column=1, row=0, sticky=tk.NSEW)
        self.open_button.grid(column=2, row=0, sticky=tk.NSEW)

    def create_popup(self):
        if len(self.controller.popups) == 0:
            from MainGUI import CoursePopup
            new_popup = CoursePopup(self.controller, self.parent, self.course)
            self.controller.popups.append(new_popup)

    def delete_self(self):
        if tkinter.messagebox.askyesno(title="Deletion confirmation", message='Are you sure you want to delete this course and all its deliverables?'):
            self.pack_forget()
            self.controller.course_nodes.remove(self)
            self.controller.courses.remove(self.course)
            self.controller.frames[0].update_courses()

    def toggle_open(self):
        self.open.set(not self.open.get())
        if self.open.get():
            self.arrow_symbol.set(u"\u25B2")
            self.button_frame.grid(column=0, row=1, sticky=tk.NSEW)
            self.deliverables_frame.grid(column=0, row=2, columnspan=3, sticky=tk.NSEW)
            self.edit_button.grid(column=0, row=0)
            self.delete_button.grid(column=1, row=0)
            for i, deliverable in enumerate(self.deliverables_nodes):
                deliverable.pack(fill=tk.X, side=tk.TOP, padx=(50, 0))
        else:
            self.arrow_symbol.set(u"\u25BC")
            self.edit_button.grid_forget()
            self.delete_button.grid_forget()
            for deliverable in self.deliverables_nodes:
                deliverable.pack_forget()
            self.button_frame.grid_forget()
            self.deliverables_frame.grid_forget()


class DeliverableNode(tk.Frame):
    def __init__(self, controller, parent, deliverable):
        super().__init__(parent)
        self.controller = controller
        self.parent = parent
        self.deliverable = deliverable

        self.rowconfigure(index=0, weight=1)
        self.columnconfigure(index=0, weight=0)
        self.columnconfigure(index=1, weight=1)
        self.columnconfigure(index=2, weight=0)

        # Deliverable labels
        self.deliverable_label = ttk.Label(self, text=self.deliverable.name, font='Georgia, 16', wraplength=150)
        self.label_frame = tk.Frame(self)
        self.label_frame.columnconfigure(index=0, weight=1)
        self.label_frame.rowconfigure(index=0, weight=0)
        self.label_frame.rowconfigure(index=1, weight=0)
        self.due_label = ttk.Label(self.label_frame, text="Due " + self.deliverable.due_date.strftime('%B %d, %Y'), font='Georgia, 12')
        self.worth_label = ttk.Label(self.label_frame, text=f"Worth {self.deliverable.weight}%", font='Georgia, 12')

        # Edit/delete buttons
        self.button_frame = tk.Frame(self)
        self.button_frame.columnconfigure(index=0, weight=1)
        self.button_frame.columnconfigure(index=1, weight=1)
        self.button_frame.rowconfigure(index=0, weight=0)
        self.button_frame.rowconfigure(index=1, weight=0)
        self.completed_button_text = tk.StringVar()
        self.graded_button_text = tk.StringVar()
        self.completed_button_text.set('Mark completed' if self.deliverable in self.deliverable.course.incomplete_deliverables else 'Unmark completed')
        self.graded_button_text.set('Unmark graded' if self.deliverable in self.deliverable.course.graded_deliverables else 'Mark graded')
        self.mark_completed_button = ttk.Button(self.button_frame, textvariable=self.completed_button_text, command=self.toggle_completed)
        self.mark_graded_button = ttk.Button(self.button_frame, textvariable=self.graded_button_text, command=self.toggle_graded)
        self.edit_button = ttk.Button(self.button_frame, text='Edit', command=self.create_popup)
        self.delete_button = ttk.Button(self.button_frame, text='Delete', command=self.delete_self)

        # Organize on screen
        self.deliverable_label.grid(column=0, row=0)
        self.label_frame.grid(column=1, row=0, sticky=tk.NSEW)
        self.due_label.grid(column=0, row=0)
        self.worth_label.grid(column=0, row=1)
        self.button_frame.grid(column=2, row=0)
        self.mark_completed_button.grid(column=0, row=0, sticky=tk.NSEW)
        self.mark_graded_button.grid(column=1, row=0, sticky=tk.NSEW)
        self.edit_button.grid(column=0, row=1, sticky=tk.NSEW)
        self.delete_button.grid(column=1, row=1, sticky=tk.NSEW)

    def delete_self(self):
        if tkinter.messagebox.askyesno(title="Deletion confirmation", message='Are you sure you want to delete this deliverable?'):
            self.pack_forget()
            self.deliverable.course.delete_incomplete_deliverable(self.deliverable.course.incomplete_deliverables.index(self.deliverable))
            self.controller.frames[0].update_courses()

    def create_popup(self):
        if len(self.controller.popups) == 0:
            from MainGUI import DeliverablePopup
            new_popup = DeliverablePopup(self.controller, self.parent, self.deliverable.course, self.deliverable)
            self.controller.popups.append(new_popup)

    def toggle_completed(self):
        if self.deliverable in self.deliverable.course.incomplete_deliverables:
            self.deliverable.course.completed_deliverables.append(self.deliverable)
            self.deliverable.course.incomplete_deliverables.remove(self.deliverable)
        else:
            self.deliverable.course.incomplete_deliverables.append(self.deliverable)
            self.deliverable.course.completed_deliverables.remove(self.deliverable)
        
        self.completed_button_text.set('Mark completed' if self.deliverable in self.deliverable.course.incomplete_deliverables else 'Unmark completed')
    
    def toggle_graded(self):
        if self.deliverable in self.deliverable.course.incomplete_deliverables:
            self.deliverable.course.graded_deliverables.append(self.deliverable)
            self.deliverable.course.incomplete_deliverables.remove(self.deliverable)
        elif self.deliverable in self.deliverable.course.completed_deliverables:
            self.deliverable.course.graded_deliverables.append(self.deliverable)
            self.deliverable.course.completed_deliverables.remove(self.deliverable)
        else:
            self.deliverable.course.incomplete_deliverables.append(self.deliverable)
            self.deliverable.course.graded_deliverables.remove(self.deliverable)
        
        self.completed_button_text.set('Mark completed' if self.deliverable in self.deliverable.course.incomplete_deliverables else 'Unmark completed')
        self.graded_button_text.set('Unmark graded' if self.deliverable in self.deliverable.course.graded_deliverables else 'Mark graded')

class AddNewCourseNode(tk.Frame):
    def __init__(self, controller, parent):
        super().__init__(parent)
        self.controller = controller
        self.parent = parent

        # Add new deliverable button
        self.add_button = ttk.Button(self, text='+ Add new course', command=self.create_popup)

        # Organize on screen
        self.add_button.pack(expand=True, fill='both')

    def create_popup(self):
        if len(self.controller.popups) == 0:
            from MainGUI import CoursePopup
            new_popup = CoursePopup(self.controller, self.parent)
            self.controller.popups.append(new_popup)


class AddNewDeliverableNode(tk.Frame):
    def __init__(self, controller, parent, course):
        super().__init__(parent)
        self.controller = controller
        self.parent = parent
        self.course = course

        # Add new deliverable button
        self.add_button = ttk.Button(self, text='+ Add new deliverable', command=self.create_popup)

        # Organize on screen
        self.add_button.pack(expand=True, fill='both')

    def create_popup(self):
        if len(self.controller.popups) == 0:
            from MainGUI import DeliverablePopup
            new_popup = DeliverablePopup(self.controller, self.parent, self.course)
            self.controller.popups.append(new_popup)

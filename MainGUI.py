import tkinter as tk
import tkinter.ttk as ttk
import numpy as np
import tkcalendar as tkc
import tktimepicker as tkp
import datetime as dt
from GGClasses import *
from GGFunctions import *
import json
import os
import threading

from Google_Calendar_API import GoogleCalendarModule


class MainGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.courses = []

        self.course_nodes = []

        self.manager = None
        self.googleCalendarManager = None

        self.title('GradeGuard')
        self.geometry('720x480')
        self.protocol("WM_DELETE_WINDOW", self.save_to_json)
        self.wm_state('zoomed')
        self.popups = []

        self.unassigned_events = None

        # Check data.json file to see if it exists (and if so, check if it is empty)
        if os.path.isfile('data.json'):
            file = open('data.json')
            file_contents = file.read()
            file.close()
            if not file_contents:
                file = open('data.json', 'w')
                file.write('{ "courses" : [] }')
                file.close()
        else:
            file = open('data.json', 'w')
            file.write('{ "courses" : [] }')
            file.close()
        self.read_from_json()

        # Update grade info
        for course in self.courses:
            course.update_grade_info()

        self.frames = (FrontPageGUI(self),)

        for i in self.frames:
            i.pack(expand=True, fill=tk.BOTH)

        self.frames[0].tkraise()

    def update_courses(self):
        self.frames[0].update_courses()

    def get_all_incomplete_deliverables(self):
        all_deliverables = []
        for course in self.courses:
            for deliverable in course.incomplete_deliverables:
                all_deliverables.append(deliverable)
        return all_deliverables

    def save_to_json(self):
        main_dict = {'courses': []}
        file = open('data.json', 'w')
        file.close()
        file = open('data.json', 'a')
        for course in self.courses:
            course_entry = course.__dict__
            course_entry.pop('course_node')
            for i, deliverable in enumerate(course_entry['incomplete_deliverables']):
                course_entry['incomplete_deliverables'][i] = course_entry['incomplete_deliverables'][i].__dict__
                if course_entry['incomplete_deliverables'][i]['due_date'] is not None:
                    course_entry['incomplete_deliverables'][i]['due_date'] = dt.datetime.combine(
                        date=course_entry['incomplete_deliverables'][i]['due_date'],
                        time=course_entry['incomplete_deliverables'][i]['due_time']).isoformat()
                course_entry['incomplete_deliverables'][i].pop('course')
                course_entry['incomplete_deliverables'][i].pop('due_time')
            for i, deliverable in enumerate(course_entry['completed_deliverables']):
                course_entry['completed_deliverables'][i] = course_entry['completed_deliverables'][i].__dict__
                if course_entry['completed_deliverables'][i]['due_date'] is not None:
                    course_entry['completed_deliverables'][i]['due_date'] = dt.datetime.combine(
                        date=course_entry['completed_deliverables'][i]['due_date'],
                        time=course_entry['completed_deliverables'][i]['due_time']).isoformat()
                course_entry['completed_deliverables'][i].pop('course')
                course_entry['completed_deliverables'][i].pop('due_time')
            for i, deliverable in enumerate(course_entry['graded_deliverables']):
                course_entry['graded_deliverables'][i] = course_entry['graded_deliverables'][i].__dict__
                if course_entry['graded_deliverables'][i]['due_date'] is not None:
                    course_entry['graded_deliverables'][i]['due_date'] = dt.datetime.combine(
                        date=course_entry['graded_deliverables'][i]['due_date'],
                        time=course_entry['graded_deliverables'][i]['due_time']).isoformat()
                course_entry['graded_deliverables'][i].pop('course')
                course_entry['graded_deliverables'][i].pop('due_time')
            main_dict['courses'].append(course_entry)
        file.write(json.dumps(main_dict, indent=4))
        file.close()
        self.destroy()

    def read_from_json(self, filename='data.json'):
        file = open(filename)
        data_dict = json.loads(file.read())
        file.close()

        for course in data_dict['courses']:
            new_course = Course(course['name'], course['min_desired_grade'])
            for incomplete_deliverable in course['incomplete_deliverables']:
                new_deliverable = Deliverable(new_course,
                                              incomplete_deliverable['name'],
                                              incomplete_deliverable['weight'],
                                              incomplete_deliverable['description'],
                                              dt.datetime.fromisoformat(
                                                  incomplete_deliverable['due_date']),
                                              incomplete_deliverable['grade'],
                                              incomplete_deliverable['time_needed'],
                                              incomplete_deliverable['min_start'],
                                              incomplete_deliverable['required']
                                              )
                new_deliverable.due_time = new_deliverable.due_date.time()
                new_deliverable.due_date = new_deliverable.due_date.date()
                new_course.incomplete_deliverables.append(new_deliverable)
            for completed_deliverable in course['completed_deliverables']:
                new_deliverable = Deliverable(new_course,
                                              completed_deliverable['name'],
                                              completed_deliverable['weight'],
                                              completed_deliverable['description'],
                                              dt.datetime.fromisoformat(
                                                  completed_deliverable['due_date']),
                                              completed_deliverable['grade'],
                                              incomplete_deliverable['time_needed'],
                                              completed_deliverable['min_start'],
                                              completed_deliverable['required']
                                              )
                new_deliverable.due_time = new_deliverable.due_date.time()
                new_deliverable.due_date = new_deliverable.due_date.date()
                new_course.completed_deliverables.append(new_deliverable)
            for graded_deliverable in course['graded_deliverables']:
                new_deliverable = Deliverable(new_course,
                                              graded_deliverable['name'],
                                              graded_deliverable['weight'],
                                              graded_deliverable['description'],
                                              dt.datetime.fromisoformat(
                                                  graded_deliverable['due_date']),
                                              graded_deliverable['grade'],
                                              incomplete_deliverable['time_needed'],
                                              graded_deliverable['min_start'],
                                              graded_deliverable['required']
                                              )
                new_deliverable.due_time = new_deliverable.due_date.time()
                new_deliverable.due_date = new_deliverable.due_date.date()
                new_course.graded_deliverables.append(new_deliverable)
            self.courses.append(new_course)


class FrontPageGUI(tk.Frame):
    def __init__(self, controller):
        super().__init__()
        self.new_popup = None
        self.controller = controller
        self.course_list_hovered = False
        self.cals_list_hovered = False

        # Set up frame's grid
        self.columnconfigure(index=0, weight=1)
        self.columnconfigure(index=1, weight=1)
        self.rowconfigure(index=0, weight=0)
        self.rowconfigure(index=1, weight=0)
        self.rowconfigure(index=2, weight=0)

        # Labels
        self.course_label = ttk.Label(self, text='Course', font='Georgia, 20')
        self.priorities_label = ttk.Label(self, text=f'Priorities as of {dt.datetime.now().strftime("%B %d, %Y")}',
                                          font='Georgia, 20')

        self.course_label.grid(column=0, row=0, sticky=tk.NW, padx=10)
        self.priorities_label.grid(column=1, row=0, sticky=tk.NW)

        # Course & deliverables treeview
        self.scrollbar_frame = tk.Frame(
            self)
        self.treeview_scrollbar = tk.Scrollbar(
            self.scrollbar_frame, orient=tk.VERTICAL)
        self.treeview_canvas = tk.Canvas(
            self.scrollbar_frame, width=720)
        self.scrollbar_frame.grid(column=0, row=1, sticky=tk.NSEW, rowspan=2)

        self.inner_frame = tk.Frame(
            self.treeview_canvas)
        for course in self.controller.courses:
            new_node = CourseNode(self.controller, self.inner_frame, course)
            self.controller.course_nodes.append(new_node)
            course.course_node = new_node
            new_node.pack(fill=tk.X, side=tk.TOP)
        self.add_course_node = AddNewCourseNode(
            self.controller, self.inner_frame)
        self.add_course_node.pack(fill=tk.X, side=tk.BOTTOM)
        self.inner_frame_id = self.treeview_canvas.create_window(
            10, 10, window=self.inner_frame, anchor=tk.NW)

        self.update_idletasks()
        self.treeview_scrollbar.config(command=self.treeview_canvas.yview)
        self.treeview_canvas.config(scrollregion=(
            0, 0, 0, self.inner_frame.winfo_reqheight() + 15))
        self.treeview_canvas.pack(
            side=tk.LEFT, expand=True, fill=tk.BOTH, padx=10, pady=10)
        self.treeview_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.treeview_canvas.config(yscrollcommand=self.treeview_scrollbar.set)

        self.treeview_canvas.bind('<Configure>', self.update_course_format)
        self.inner_frame.bind('<Configure>', self.update_scroll_region)
        self.scrollbar_frame.bind_all("<MouseWheel>", self.on_mousewheel)

        def set_course_list_hovered(event):
            self.course_list_hovered = True

        def reset_course_list_hovered(event):
            self.course_list_hovered = False
        self.scrollbar_frame.bind('<Enter>', set_course_list_hovered)
        self.scrollbar_frame.bind('<Leave>', reset_course_list_hovered)

        # Priorities menu
        self.priorities_frame = tk.Frame(
            self)
        self.priorities_columns = (
            'Priority_level', 'deliverable_name', 'due_date', 'worth')
        self.priorities_treeview = ttk.Treeview(
            self.priorities_frame, columns=self.priorities_columns, show='headings')

        self.priorities_treeview.heading('Priority_level', text='Priority')
        self.priorities_treeview.heading('deliverable_name', text='Name')
        self.priorities_treeview.heading('due_date', text='Due date')
        self.priorities_treeview.heading('worth', text='Worth')

        self.priorities_frame.bind('<Configure>', self.update_priority_widths)

        # Generate priorities list
        self.sorted_deliverables = get_priority_ranks(self.controller.courses)

        self.non_priority_index = len(flatten(self.sorted_deliverables[:2]))
        self.sorted_deliverables = flatten(self.sorted_deliverables)

        # Add data to treeview
        for i, deliverable in enumerate(self.sorted_deliverables):
            self.priorities_treeview.insert('', tk.END, values=(
                i + 1, deliverable.course.name + ': ' +
                deliverable.name, deliverable.due_date.strftime('%B %d, %Y'),
                deliverable.weight))

        # Gray out deliverables that the user cannot work on yet
        children = self.priorities_treeview.get_children()
        for i in range(self.non_priority_index, len(self.sorted_deliverables)):
            self.priorities_treeview.item(children[i], tags='disabled')
        self.priorities_treeview.tag_configure(
            tagname='disabled', foreground='gray')

        self.refresh_priorities_button = ttk.Button(
            self.priorities_frame, text='Refresh priorities', command=self.update_priority_tree)

        self.priorities_frame.grid(column=1, row=1, sticky=tk.NSEW)
        self.priorities_treeview.pack(padx=10)
        self.refresh_priorities_button.pack(side=tk.TOP, padx=10)

        # Google Calendar menu
        self.google_frame = tk.Frame(
            self)

        # Set up Google frame's grid
        self.google_frame.columnconfigure(index=0, weight=1)
        self.google_frame.columnconfigure(index=1, weight=1)
        self.google_frame.rowconfigure(index=0, weight=1)
        self.google_frame.rowconfigure(index=1, weight=1)
        self.google_frame.rowconfigure(index=2, weight=1)
        self.google_frame.rowconfigure(index=3, weight=1)
        self.google_frame.rowconfigure(index=4, weight=1)
        self.google_frame.rowconfigure(index=5, weight=1)
        self.google_frame.rowconfigure(index=6, weight=1)

        self.google_title = ttk.Label(
            self.google_frame, text="Google Calendar Populator", font='Georgia, 20')
        self.google_title.grid(column=0, row=0)

        if not self.controller.googleCalendarManager:
            self.googleSignInButton = ttk.Button(self.google_frame, text='Sign in with Google',
                                                 command=self.sign_in_Google)
            self.googleSignInButton.grid(column=0, row=1)

        self.google_frame.grid(column=1, row=2, sticky=tk.NSEW)

        self.update_idletasks()
        column_width = self.priorities_frame.winfo_reqwidth() // len(self.priorities_columns)
        self.priorities_treeview.column(
            'Priority_level', width=column_width, anchor=tk.CENTER)
        self.priorities_treeview.column(
            'deliverable_name', width=column_width, anchor=tk.CENTER)
        self.priorities_treeview.column(
            'due_date', width=column_width, anchor=tk.CENTER)
        self.priorities_treeview.column(
            'worth', width=column_width, anchor=tk.CENTER)

    def sign_in_Google(self):
        self.controller.googleCalendarManager = GoogleCalendarModule.GoogleCalendarManager()
        self.googleSignInButton.grid_forget()

        # "Populate from..." label
        self.populate_from_label = ttk.Label(
            self.google_frame, text="Populate from...", font='Georgia, 16')
        self.populate_from_label.grid(column=0, row=1, sticky=tk.W)

        # Start datetime selection frame
        self.start_datetime_frame = tk.Frame(self.google_frame)
        self.start_datetime_frame.grid(column=0, row=2, sticky=tk.NSEW)

        # "Now" checkbox
        self.start_datetime_now_var = tk.IntVar(self, 1)    # true by default
        self.start_datetime_now_checkbox = ttk.Checkbutton(
            self.start_datetime_frame, text='Now', variable=self.start_datetime_now_var, command=self.google_start_now_checkbox)
        self.start_datetime_now_checkbox.pack(side=tk.LEFT)

        # start datetime selectors
        # Add calendar picker due date and time
        self.start_datetime_picker_frame = tk.Frame(self.start_datetime_frame)
        self.start_datetime_picker_frame.pack(
            padx=(20, 0), pady=10, side=tk.LEFT)
        self.start_date_label = ttk.Label(
            self.start_datetime_picker_frame, text='Date: ', font='georgia, 12', state=tk.DISABLED)
        self.start_date_label.pack(pady=10, side=tk.LEFT)
        self.start_date_entry = tkc.DateEntry(
            self.start_datetime_picker_frame, state=tk.DISABLED)
        self.start_date_entry.pack(side=tk.LEFT)
        self.start_time_label = ttk.Label(
            self.start_datetime_picker_frame, text='Time: ', font='georgia, 12', state=tk.DISABLED)
        self.start_time_label.pack(padx=(20, 0), pady=10, side=tk.LEFT)
        self.start_time_entry = tkp.SpinTimePickerOld(
            self.start_datetime_picker_frame)
        toggle_tk_state(self.start_time_entry, tk.DISABLED)
        self.start_time_entry.addAll(tkp.constants.HOURS12)
        self.start_time_entry.pack(side=tk.LEFT, padx=(10, 0))

        # Technically bad practice to alter these manually, but this class is too rigid as-is...
        self.start_time_hr = tk.StringVar(self, '12')
        self.start_time_min = tk.StringVar(self, '00')
        self.start_time_entry.period_var.set('a.m.')
        self.start_time_entry._12HrsTime.config(
            width=2, textvariable=self.start_time_hr)
        self.start_time_entry._minutes.config(
            width=2, textvariable=self.start_time_min)
        self.start_time_entry._period.config(width=4)

        self.populate_from_label = ttk.Label(
            self.google_frame, text="Until...", font='Georgia, 16')
        self.populate_from_label.grid(column=0, row=3, sticky=tk.W)

        # "Until..." label
        self.populate_from_label = ttk.Label(
            self.google_frame, text="Until...", font='Georgia, 16')
        self.populate_from_label.grid(column=0, row=3, sticky=tk.W)

        # End datetime selection frame
        self.end_datetime_frame = tk.Frame(self.google_frame)
        self.end_datetime_frame.grid(column=0, row=4, sticky=tk.NSEW)

        # Add calendar picker for date and time
        self.end_datetime_picker_frame = tk.Frame(self.end_datetime_frame)
        self.end_datetime_picker_frame.pack(pady=10, side=tk.LEFT)
        self.end_date_label = ttk.Label(
            self.end_datetime_picker_frame, text='Date: ', font='georgia, 12')
        self.end_date_label.pack(pady=10, side=tk.LEFT)
        self.end_date_entry = tkc.DateEntry(self.end_datetime_picker_frame)
        self.end_date_entry.pack(side=tk.LEFT)
        self.end_time_label = ttk.Label(
            self.end_datetime_picker_frame, text='Time: ', font='georgia, 12')
        self.end_time_label.pack(padx=(20, 0), pady=10, side=tk.LEFT)
        self.end_time_entry = tkp.SpinTimePickerOld(
            self.end_datetime_picker_frame)
        self.end_time_entry.addAll(tkp.constants.HOURS12)
        self.end_time_entry.pack(side=tk.LEFT, padx=(10, 0))

        # Technically bad practice to alter these manually, but this class is too rigid as-is...
        self.end_time_hr = tk.StringVar(self, '11')
        self.end_time_min = tk.StringVar(self, '59')
        self.end_time_entry.period_var.set('p.m.')
        self.end_time_entry._12HrsTime.config(
            width=2, textvariable=self.end_time_hr)
        self.end_time_entry._minutes.config(
            width=2, textvariable=self.end_time_min)
        self.end_time_entry._period.config(width=4)

        # Separate "Populate" and "Assign" buttons + "Delete all future" button
        self.pop_assign_buttons_frame = tk.Frame(self.google_frame)
        self.pop_assign_buttons_frame.columnconfigure(index=0, weight=1)
        self.pop_assign_buttons_frame.columnconfigure(index=1, weight=1)
        self.pop_assign_buttons_frame.columnconfigure(index=2, weight=1)
        self.pop_assign_buttons_frame.rowconfigure(index=0, weight=1)
        self.pop_assign_buttons_frame.grid(column=0, row=5, sticky=tk.NSEW)
        self.populate_button = ttk.Button(
            self.pop_assign_buttons_frame, text="Populate", command=self.google_populate_button_clicked)
        self.populate_button.grid(
            column=0, row=0, sticky=tk.NSEW, padx=10, pady=10)
        self.assign_button = ttk.Button(
            self.pop_assign_buttons_frame, text="Assign", command=self.google_assign_button_clicked)
        self.assign_button.grid(
            column=1, row=0, sticky=tk.NSEW, padx=10, pady=10)
        self.delete_all_button = ttk.Button(
            self.pop_assign_buttons_frame, text="Delete All Future Sessions", command=self.delete_all_future_button_clicked)
        self.delete_all_button.grid(
            column=2, row=0, sticky=tk.NSEW, padx=10, pady=10)

        # Combined "Populate & Assign" button
        self.pop_assign_button = ttk.Button(
            self.google_frame, text="Populate & Assign", command=self.google_populate_and_assign_button_clicked)
        self.pop_assign_button.grid(
            column=0, row=6, sticky=tk.NSEW, padx=10, pady=10)

        # "Included calendars" label
        self.included_cals_label = ttk.Label(
            self.google_frame, text="Included Calendars", font='Georgia, 16')
        self.included_cals_label.grid(column=1, row=1, sticky=tk.W)

        # Included calendars list
        self.cal_scrollbar_frame = tk.Frame(self.google_frame)
        self.cal_scrollbar_frame.grid(
            column=1, row=2, sticky=tk.NSEW, rowspan=6)
        self.cal_scrollbar = tk.Scrollbar(
            self.cal_scrollbar_frame, orient=tk.VERTICAL)
        self.cal_canvas = tk.Canvas(self.cal_scrollbar_frame, width=720)

        self.cal_inner_frame = tk.Frame(self.cal_canvas)
        self.loading_label = ttk.Label(
            self.cal_inner_frame, text="Loading calendars...", font='Georgia, 12')
        self.loading_label.pack(side=tk.LEFT)

        # Create thread to fetch calendar data
        self.cal_thread = threading.Thread(
            target=self.google_fetch_cals_thread)
        self.cal_thread.start()

        self.cal_inner_frame_id = self.cal_canvas.create_window(
            10, 10, window=self.cal_inner_frame, anchor=tk.NW)

        self.update_idletasks()
        self.cal_scrollbar.config(command=self.cal_canvas.yview)
        self.cal_canvas.config(scrollregion=(
            0, 0, 0, self.cal_inner_frame.winfo_reqheight() + 15))
        self.cal_canvas.pack(side=tk.LEFT, expand=True,
                             fill=tk.BOTH, padx=10, pady=10)
        self.cal_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.cal_canvas.config(yscrollcommand=self.cal_scrollbar.set)

        def set_cals_list_hovered(event):
            self.cals_list_hovered = True

        def reset_cals_list_hovered(event):
            self.cals_list_hovered = False
        self.cal_scrollbar_frame.bind('<Enter>', set_cals_list_hovered)
        self.cal_scrollbar_frame.bind('<Leave>', reset_cals_list_hovered)

        self.google_frame.grid(column=1, row=2, sticky=tk.NSEW)

    def google_fetch_cals_thread(self):
        self.calendar_list = self.controller.googleCalendarManager.get_all_calendars()
        self.google_list_all_calendars()

    def google_list_all_calendars(self):
        self.loading_label.pack_forget()
        self.calendar_list_states = []
        for i, cal in enumerate(self.calendar_list):
            # Checkbox to include calendar
            # All calendars included by default
            self.calendar_list_states.append(tk.IntVar(self, 1))
            include_calendar_checkbox = ttk.Checkbutton(
                self.cal_inner_frame, text=cal, variable=self.calendar_list_states[i], command=self.google_cal_checkbox_toggled)
            include_calendar_checkbox.pack(side=tk.TOP, anchor=tk.W)
            self.cal_canvas.config(scrollregion=(
                0, 0, 0, include_calendar_checkbox.winfo_reqheight()*len(self.calendar_list) + 15))

    def google_cal_checkbox_toggled(self):
        self.controller.googleCalendarManager.excluded_cals = []
        assert (len(self.calendar_list) == len(self.calendar_list_states))
        for i in range(len(self.calendar_list)):
            if not self.calendar_list_states[i].get():
                self.controller.googleCalendarManager.excluded_cals.append(
                    self.calendar_list[i])

    def google_populate_button_clicked(self):
        toggle_tk_state(self.google_frame, tk.DISABLED)
        self.populator_thread = threading.Thread(
            target=self.populator_thread_operation)
        self.populator_thread.start()

    def google_assign_button_clicked(self):
        toggle_tk_state(self.google_frame, tk.DISABLED)
        self.assigner_thread = threading.Thread(
            target=self.assigner_thread_operation)
        self.assigner_thread.start()

    def google_populate_and_assign_button_clicked(self):
        toggle_tk_state(self.google_frame, tk.DISABLED)
        self.populator_and_assigner_thread = threading.Thread(
            target=self.populator_and_assigner_thread_operation)
        self.populator_and_assigner_thread.start()

    def populator_and_assigner_thread_operation(self):
        self.populator_thread_operation()
        toggle_tk_state(self.google_frame, tk.DISABLED)
        self.assigner_thread_operation()

    def populator_thread_operation(self):
        if self.start_datetime_now_var.get() != 1:
            start_date_val = dt.datetime.combine(self.start_date_entry.get_date(), dt.time(
                int(self.start_time_hr.get()), int(self.start_time_min.get())))
        else:
            start_date_val = dt.datetime.now()
        end_date_val = dt.datetime.combine(self.end_date_entry.get_date(), dt.time(
            int(self.end_time_hr.get()), int(self.end_time_min.get())))
        self.controller.unassigned_events = self.controller.googleCalendarManager.fill_calendar_range_parallel(
            start_date_val, end_date_val)
        start_state = tk.DISABLED if self.start_datetime_now_var.get() == 1 else tk.NORMAL
        toggle_tk_state(self.google_frame, tk.NORMAL)
        self.start_date_label.config(state=start_state)
        self.start_date_entry.config(state=start_state)
        self.start_time_label.config(state=start_state)
        toggle_tk_state(self.start_time_entry, start_state)

    def assigner_thread_operation(self):
        if self.start_datetime_now_var.get() != 1:
            start_date_val = dt.datetime.combine(self.start_date_entry.get_date(), dt.time(
                int(self.start_time_hr.get()), int(self.start_time_min.get())))
        else:
            start_date_val = dt.datetime.now()
        end_date_val = dt.datetime.combine(self.end_date_entry.get_date(), dt.time(
            int(self.end_time_hr.get()), int(self.end_time_min.get())))

        # Estimate how many slots were already completed for each deliverable if min_start <= start_date (we don't want to rely on the user keeping study history in their calendar)
        for course in self.controller.courses:
            for deliverable in course.incomplete_deliverables:
                assert (type(deliverable) == Deliverable)
                deliverable.slots_assigned = 0

                # Check for any intersection between deliverable range and sessions range
                # if ranges do not intersect...
                if not (start_date_val.date() <= deliverable.due_date and deliverable.due_date - dt.timedelta(days=deliverable.min_start) <= end_date_val.date()):
                    deliverable.slots_assigned = deliverable.time_needed
                    continue

                # Handle case where earliest start time for the deliverable was before the sessions start
                if deliverable.due_date - dt.timedelta(days=deliverable.min_start) < start_date_val.date():
                    # Get days passed since min_start
                    days_passed = (start_date_val.date() - (deliverable.due_date - dt.timedelta(days=deliverable.min_start))).days
                    days_needed = days=deliverable.min_start
                    ratio = days_passed / days_needed
                    time_used_coeff = np.clip(
                        (np.exp(ratio) - 1.0)/(np.e - 1.0), 0.0, 1.0)
                    deliverable.slots_assigned += np.floor(
                        time_used_coeff * deliverable.time_needed)

                # Handle case where due date for the deliverable is after the sessions end
                if deliverable.due_date > end_date_val.date():
                    # Get days between min_start and sessions end
                    days_between = (end_date_val.date() - (deliverable.due_date - dt.timedelta(days=deliverable.min_start))).days
                    days_needed = days=deliverable.min_start
                    ratio = days_between / days_needed
                    time_used_coeff = 1.0 - \
                        np.clip((np.exp(ratio) - 1.0)/(np.e - 1.0), 0.0, 1.0)
                    deliverable.slots_assigned += np.floor(
                        time_used_coeff * deliverable.time_needed)

        # Now all deliverables know how many slots they should be getting in the region being assigned. 
        # We now need to iterate through each based on priority and rename each event to match.
        assert(type(self.controller.googleCalendarManager) == GoogleCalendarModule.GoogleCalendarManager)
        all_calendars = self.controller.googleCalendarManager.get_all_calendars()
        all_calendars.remove("GradeGuard study sessions")
        unassigned_events = self.controller.googleCalendarManager.get_events_in_range(start_date_val, end_date_val, all_calendars)
        sorted_deliverables = get_assignment_priority(self.controller.courses)

        for deliverable in sorted_deliverables:
            # Find indices of events whose datetimes lie outside the deliverable's range
            start_slice_index = 0
            end_slice_index = 0
            slot_count = 0
            due_datetime = dt.datetime.combine(deliverable.due_date, dt.time(hour=23, minute=59, second=59))

            for i in range(len(unassigned_events)):
                start_time = due_datetime - dt.timedelta(days=deliverable.min_start)
                event_start_time = dt.datetime.fromisoformat(unassigned_events[i]['start']['dateTime'][:-6])
                if start_time < event_start_time:
                    break
                start_slice_index = i
            for i in range(len(unassigned_events)):
                if due_datetime < dt.datetime.fromisoformat(unassigned_events[i]['end']['dateTime'][:-6]):
                    break
                end_slice_index = i
            
            if start_slice_index != end_slice_index:
                # Create sublist of events that this deliverable can be assigned to
                valid_events = unassigned_events[start_slice_index:end_slice_index]
                assigned_events_bool = [False for i in range(len(unassigned_events))]

                # Use exponential function to distribute study sessions along valid events
                assert(type(self.controller.googleCalendarManager) == GoogleCalendarModule.GoogleCalendarManager)
                assert(type(deliverable) == Deliverable)
                allocation_bool = GoogleCalendarModule.allocate_study_slots(len(valid_events), round(np.ceil(deliverable.time_needed) - deliverable.slots_assigned))
                for i in range(len(allocation_bool)):
                    if allocation_bool[i] == 1:
                        slot_count += 1
                        event_with_diff_name = valid_events[i]
                        event_with_diff_name['summary'] = deliverable.course.name + ": " + deliverable.name + " (" + str(slot_count) + "/" + str(int(deliverable.time_needed)) + ")"
                        self.controller.googleCalendarManager.update_event("GradeGuard study sessions", valid_events[i]['id'], event_with_diff_name)
                        assigned_events_bool[i] = True
                    
                # Delete events from unassigned_events that have been assigned
                new_unassigned_events = []
                for i in range(len(assigned_events_bool)):
                    if not assigned_events_bool[i]:
                        new_unassigned_events.append(unassigned_events[i])
                unassigned_events = new_unassigned_events

        # Return widget states to normal
        start_state = tk.DISABLED if self.start_datetime_now_var.get() == 1 else tk.NORMAL
        toggle_tk_state(self.google_frame, tk.NORMAL)
        self.start_date_label.config(state=start_state)
        self.start_date_entry.config(state=start_state)
        self.start_time_label.config(state=start_state)
        toggle_tk_state(self.start_time_entry, start_state)

    def delete_all_future_button_clicked(self):
        toggle_tk_state(self.google_frame, tk.DISABLED)
        self.populator_thread = threading.Thread(
            target=self.delete_all_future_thread_operation)
        self.populator_thread.start()

    def delete_all_future_thread_operation(self):
        self.controller.googleCalendarManager.delete_all_future_events()
        toggle_tk_state(self.google_frame, tk.NORMAL)
        start_state = tk.DISABLED if self.start_datetime_now_var.get() == 1 else tk.NORMAL
        self.start_date_label.config(state=start_state)
        self.start_date_entry.config(state=start_state)
        self.start_time_label.config(state=start_state)
        toggle_tk_state(self.start_time_entry, start_state)

    def google_start_now_checkbox(self):
        if self.start_datetime_now_var.get() == 1:
            self.start_date_label.config(state=tk.DISABLED)
            self.start_date_entry.config(state=tk.DISABLED)
            self.start_time_label.config(state=tk.DISABLED)
            toggle_tk_state(self.start_time_entry, tk.DISABLED)
        else:
            self.start_date_label.config(state=tk.NORMAL)
            self.start_date_entry.config(state=tk.NORMAL)
            self.start_time_label.config(state=tk.NORMAL)
            toggle_tk_state(self.start_time_entry, tk.NORMAL)

    def update_priority_widths(self, event):
        column_width = self.priorities_frame.winfo_width() // len(self.priorities_columns)
        self.priorities_treeview.column(
            'Priority_level', width=column_width, anchor=tk.CENTER)
        self.priorities_treeview.column(
            'deliverable_name', width=column_width, anchor=tk.CENTER)
        self.priorities_treeview.column(
            'due_date', width=column_width, anchor=tk.CENTER)
        self.priorities_treeview.column(
            'worth', width=column_width, anchor=tk.CENTER)

    def update_courses(self, update_priorities=True):
        for course_node in self.controller.course_nodes:
            course_node.pack_forget()
        self.controller.course_nodes.clear()
        for i, course in enumerate(self.controller.courses):
            new_node = CourseNode(self.controller, self.inner_frame, course)
            self.controller.course_nodes.append(new_node)
            course.course_node = new_node
            new_node.pack(fill=tk.X, side=tk.TOP)

        if update_priorities:
            self.update_priority_tree()

    def update_priority_tree(self):
        # Clear treeview
        for row in self.priorities_treeview.get_children():
            self.priorities_treeview.delete(row)

        # Generate priorities list
        self.update_courses(False)
        self.sorted_deliverables = flatten(
            get_priority_ranks(self.controller.courses))

        # Add data to treeview
        for i, deliverable in enumerate(self.sorted_deliverables):
            self.priorities_treeview.insert('', tk.END, values=(
                i + 1, deliverable.course.name + ': ' + deliverable.name,
                deliverable.due_date.strftime('%B %d, %Y'),
                deliverable.weight))

        # Gray out deliverables that the user cannot work on yet
        children = self.priorities_treeview.get_children()
        for i in range(self.non_priority_index, len(self.sorted_deliverables)):
            self.priorities_treeview.item(children[i], tags='disabled')
        self.priorities_treeview.tag_configure(
            tagname='disabled', foreground='gray')

        self.priorities_treeview.pack(padx=10)

    def update_course_format(self, event):
        self.treeview_canvas.itemconfig(
            self.inner_frame_id, width=event.width - 20)

    def update_scroll_region(self, event):
        self.treeview_canvas.config(scrollregion=(
            0, 0, 0, self.inner_frame.winfo_height() + 15))

    def on_mousewheel(self, event):
        if len(self.controller.popups) == 0:
            if self.course_list_hovered:
                self.treeview_canvas.yview_scroll(
                    int(-1 * (event.delta / 120)), 'units')
            if self.cals_list_hovered:
                self.cal_canvas.yview_scroll(
                    int(-1 * (event.delta / 120)), 'units')


class CoursePopup(tk.Toplevel):
    def __init__(self, controller, parent, course=None):
        super().__init__(parent)
        self.controller = controller
        self.parent = parent
        self.course = course

        # makes all other windows unresponsive until this one is closed.
        self.grab_set()

        # Set window geometry to 720x480, centered on the screen
        self.wm_geometry(get_geometry_centered(self, 720, 480))
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Set window title based on whether course is being created or edited
        if self.course is None:
            self.wm_title('New course')
            self.title_text = 'Create course'
        else:
            self.wm_title('Edit course')
            self.title_text = 'Edit course'

        # Prevent user from resizing window
        # self.wm_resizable(False, False)

        # Set up window's grid
        self.columnconfigure(index=0, weight=1)
        self.columnconfigure(index=1, weight=1)
        self.rowconfigure(index=0, weight=1)
        self.rowconfigure(index=1, weight=1)
        self.rowconfigure(index=2, weight=1)

        # Add title label
        self.title_label = ttk.Label(
            self, text=self.title_text, font='Georgia, 20')
        self.title_label.grid(column=0, row=0, sticky=tk.SW)

        # Configure canvas with scrollbar and inner window
        self.canvas_frame = tk.Frame(self)
        self.canvas_frame.grid(column=0, columnspan=2, row=1, sticky=tk.NSEW)
        self.deliverables_canvas = tk.Canvas(self.canvas_frame)
        self.deliverable_scrollbar = tk.Scrollbar(
            self.canvas_frame, command=self.deliverables_canvas.yview)
        self.deliverable_scrollbar.pack(fill=tk.Y, side=tk.RIGHT)
        self.deliverables_canvas.config(
            yscrollcommand=self.deliverable_scrollbar.set)
        self.deliverables_canvas.pack(expand=True, fill=tk.BOTH, side=tk.LEFT)
        self.scroll_frame = tk.Frame(self.deliverables_canvas)
        self.deliverables_canvas.create_window(
            0, 0, window=self.scroll_frame, anchor=tk.NW)

        # Course name label and entry
        self.name_frame = tk.Frame(self.scroll_frame)
        self.name_frame.grid(column=0, columnspan=2, row=1, sticky=tk.NSEW)
        self.name_var = tk.StringVar()
        self.name_label = ttk.Label(
            self.name_frame, text='Course name', font='georgia, 16')
        self.name_entry = ttk.Entry(
            self.name_frame, textvariable=self.name_var)
        self.name_label.pack(side=tk.LEFT)
        self.name_entry.pack(side=tk.RIGHT, expand=True, fill=tk.X)

        # Course minimum mark label and entry
        self.min_mark_frame = tk.Frame(self.scroll_frame)
        self.min_mark_frame.grid(
            column=0, columnspan=2, row=2, sticky=tk.NSEW, pady=10)
        default_min_mark_var = '50' if self.course is None else str(
            self.course.min_desired_grade)
        self.min_mark_var = tk.StringVar(self, default_min_mark_var)
        self.min_mark_label = ttk.Label(
            self.min_mark_frame, text='Minimum desired mark: ', font='georgia, 12')
        self.min_mark_entry = ttk.Entry(
            self.min_mark_frame, textvariable=self.min_mark_var, width=3)
        self.min_mark_label.pack(side=tk.LEFT)
        self.min_mark_entry.pack(side=tk.LEFT)

        # Section for adding completed/graded deliverables
        self.completed_label = ttk.Label(
            self.scroll_frame, text='Completed deliverables', font='georgia, 16')
        self.completed_label.grid(column=0, row=3, sticky=tk.W, pady=(20, 10))
        self.completed_frame = tk.Frame(self.scroll_frame)
        self.completed_frame.grid(
            column=0, columnspan=2, row=4, sticky=tk.NSEW)
        self.graded_label = ttk.Label(
            self.scroll_frame, text='Graded deliverables', font='georgia, 16')
        self.graded_label.grid(column=0, row=5, sticky=tk.W, pady=(20, 10))
        self.graded_frame = tk.Frame(self.scroll_frame)
        self.graded_frame.grid(column=0, columnspan=2, row=6, sticky=tk.NSEW)

        # Add already existing completed deliverables, if any
        self.completed_deliverables = []
        if course is not None:
            for deliverable in course.completed_deliverables:
                new_deliverable = AddCompletedDeliverable(
                    self.controller, self.completed_frame, deliverable)
                self.completed_deliverables.append(new_deliverable)
                new_deliverable.pack(fill=tk.X, side=tk.TOP)

        # Add already existing graded deliverables, if any
        self.graded_deliverables = []
        if course is not None:
            for deliverable in course.graded_deliverables:
                new_deliverable = AddGradedDeliverable(
                    self.controller, self.graded_frame, deliverable)
                self.graded_deliverables.append(new_deliverable)
                new_deliverable.pack(fill=tk.X, side=tk.TOP)

        # "Add another" button to completed frame
        self.add_completed_button = ttk.Button(self.completed_frame, text='+ Add completed deliverable',
                                               command=self.add_completed_deliverable)
        self.add_completed_button.pack(side=tk.BOTTOM)

        # "Add another" button to graded frame
        self.add_graded_button = ttk.Button(self.graded_frame, text='+ Add graded deliverable',
                                            command=self.add_graded_deliverable)
        self.add_graded_button.pack(side=tk.BOTTOM)

        # Cancel button
        self.cancel_button = ttk.Button(
            self, text='Cancel', command=self.on_closing)
        self.cancel_button.grid(
            column=0, row=5, sticky=tk.NSEW, padx=5, pady=5)

        # Create course button
        if self.course is None:
            self.submit_text = 'Create course'
            self.submit_command = self.create_course
        else:
            self.submit_text = 'Update course'
            self.submit_command = self.update_course
        self.submit_button = ttk.Button(
            self, text=self.submit_text, command=self.submit_command)
        self.submit_button.grid(
            column=1, row=5, sticky=tk.NSEW, padx=5, pady=5)

        # Fill in fields if course is being edited
        if self.course is not None:
            self.name_var.set(self.course.name)

        self.update_idletasks()
        self.deliverables_canvas.config(scrollregion=(
            0, 0, 0, self.scroll_frame.winfo_reqheight()))

        self.scroll_frame.bind('<Configure>', self.update_scroll_region)
        self.bind('<MouseWheel>', self.on_mousewheel)

    def create_course(self):
        new_course = Course(self.name_var.get(), int(self.min_mark_var.get()))
        for deliverable in self.completed_deliverables:
            new_deliverable = Deliverable(new_course,
                                          deliverable.name_var.get(),
                                          float(deliverable.worth_var.get()),
                                          deliverable.description_text.get('1.0', tk.END))
            new_course.add_completed_deliverable(deliverable=new_deliverable)
        for deliverable in self.graded_deliverables:
            new_deliverable = Deliverable(new_course,
                                          deliverable.name_var.get(),
                                          float(deliverable.worth_var.get()),
                                          deliverable.description_text.get(
                                              '1.0', tk.END),
                                          grade=float(deliverable.grade_var.get()))
            new_course.add_graded_deliverable(deliverable=new_deliverable)
        new_course.update_grade_info()
        self.controller.courses.append(new_course)
        self.on_closing()

    def update_course(self):
        index = self.controller.courses.index(self.course)
        new_course = Course(self.name_var.get(), int(self.min_mark_var.get()))
        new_course.incomplete_deliverables = self.controller.courses[index].incomplete_deliverables
        for deliverable in new_course.incomplete_deliverables:
            deliverable.course = new_course
        for deliverable in self.completed_deliverables:
            new_deliverable = Deliverable(new_course,
                                          deliverable.name_var.get(),
                                          float(deliverable.worth_var.get()),
                                          deliverable.description_text.get('1.0', tk.END))
            new_course.add_completed_deliverable(deliverable=new_deliverable)
        for deliverable in self.graded_deliverables:
            new_deliverable = Deliverable(new_course,
                                          deliverable.name_var.get(),
                                          float(deliverable.worth_var.get()),
                                          deliverable.description_text.get(
                                              '1.0', tk.END),
                                          grade=float(deliverable.grade_var.get()))
            new_course.add_graded_deliverable(deliverable=new_deliverable)
        new_course.update_grade_info()
        self.controller.courses.pop(index)
        self.controller.courses.insert(index, new_course)
        self.on_closing()

    def update_scroll_region(self, event):
        self.deliverables_canvas.config(scrollregion=(
            0, 0, 0, self.scroll_frame.winfo_height()))

    def add_completed_deliverable(self):
        new_deliverable = AddCompletedDeliverable(
            self.controller, self.completed_frame)
        self.completed_deliverables.append(new_deliverable)
        new_deliverable.pack(fill=tk.X, side=tk.TOP)

    def add_graded_deliverable(self):
        new_deliverable = AddGradedDeliverable(
            self.controller, self.graded_frame)
        self.graded_deliverables.append(new_deliverable)
        new_deliverable.pack(fill=tk.X, side=tk.TOP)

    def on_closing(self):
        self.controller.popups.remove(self)
        self.controller.frames[0].update_courses()
        self.destroy()

    def on_mousewheel(self, event):
        self.deliverables_canvas.yview_scroll(
            int(-1 * (event.delta / 120)), 'units')


class AddCompletedDeliverable(tk.Frame):
    def __init__(self, controller, parent, deliverable=None):
        super().__init__(parent)
        self.controller = controller
        self.parent = parent
        self.deliverable = deliverable

        # Configure grid
        self.columnconfigure(index=0, weight=0)
        self.columnconfigure(index=1, weight=0)
        self.columnconfigure(index=2, weight=0)
        self.columnconfigure(index=3, weight=0)
        self.columnconfigure(index=4, weight=0)
        self.rowconfigure(index=0, weight=1)
        self.rowconfigure(index=1, weight=1)
        self.rowconfigure(index=2, weight=1)
        self.rowconfigure(index=3, weight=1)
        self.rowconfigure(index=4, weight=1)

        # "Add deliverable" title
        self.deliverable_title = ttk.Label(
            self, text="New deliverable", font='georgia, 16')
        self.deliverable_title.grid(
            column=0, columnspan=4, row=0, sticky=tk.NW, pady=(0, 10))

        # Configure name and worth entries
        self.name_var = tk.StringVar()
        self.name_label = ttk.Label(self, text='Name', font='georgia, 12')
        self.name_entry = ttk.Entry(self, textvariable=self.name_var)
        self.worth_var = tk.StringVar()
        self.worth_label = ttk.Label(
            self, text='Worth (%)', font='georgia, 12')
        self.worth_entry = ttk.Entry(self, textvariable=self.worth_var)
        self.name_label.grid(column=0, row=1, sticky=tk.E)
        self.name_entry.grid(column=1, row=1, sticky=tk.EW)
        self.worth_label.grid(column=2, row=1, sticky=tk.E)
        self.worth_entry.grid(column=3, row=1, sticky=tk.EW)

        # Add description field
        self.description_label = ttk.Label(
            self, text="Description:", font='Georgia, 12')
        self.description_text = tk.Text(self, width=50, height=5)
        self.description_label.grid(
            column=0, columnspan=4, row=2, sticky=tk.SW, pady=(10, 0))
        self.description_text.grid(
            column=0, columnspan=4, row=3, sticky=tk.NSEW, padx=20, pady=10)

        # Add "remove" button
        self.remove_button = ttk.Button(
            self, text='Remove', command=self.remove_self)
        self.remove_button.grid(
            column=4, row=0, rowspan=4, sticky=tk.NSEW, padx=(20, 0))

        # Fill fields if the course/deliverable is being edited
        if self.deliverable is not None:
            self.name_var.set(self.deliverable.name)
            self.worth_var.set(self.deliverable.weight)
            self.description_text.insert("1.0", self.deliverable.description)

    def remove_self(self):
        self.pack_forget()
        self.winfo_toplevel().completed_deliverables.remove(self)
        self.destroy()


class AddGradedDeliverable(tk.Frame):
    def __init__(self, controller, parent, deliverable=None):
        super().__init__(parent)
        self.controller = controller
        self.parent = parent
        self.deliverable = deliverable

        # Configure grid
        self.columnconfigure(index=0, weight=0)
        self.columnconfigure(index=1, weight=0)
        self.columnconfigure(index=2, weight=0)
        self.columnconfigure(index=3, weight=0)
        self.columnconfigure(index=4, weight=0)
        self.rowconfigure(index=0, weight=1)
        self.rowconfigure(index=1, weight=1)
        self.rowconfigure(index=2, weight=1)
        self.rowconfigure(index=3, weight=1)
        self.rowconfigure(index=4, weight=1)

        # "Add deliverable" title
        self.deliverable_title = ttk.Label(
            self, text="New deliverable", font='georgia, 16')
        self.deliverable_title.grid(
            column=0, columnspan=4, row=0, sticky=tk.NW, pady=(0, 10))

        # Configure name and worth entries
        self.entry_frame = tk.Frame(self)
        self.entry_frame.rowconfigure(index=0, weight=1)
        self.entry_frame.columnconfigure(index=0, weight=1)
        self.entry_frame.columnconfigure(index=1, weight=1)
        self.entry_frame.columnconfigure(index=2, weight=1)
        self.entry_frame.columnconfigure(index=3, weight=1)
        self.entry_frame.columnconfigure(index=4, weight=1)
        self.entry_frame.columnconfigure(index=5, weight=1)
        self.entry_frame.grid(column=0, columnspan=4, row=1, sticky=tk.NSEW)
        self.name_var = tk.StringVar()
        self.name_label = ttk.Label(
            self.entry_frame, text='Name', font='georgia, 12')
        self.name_entry = ttk.Entry(
            self.entry_frame, textvariable=self.name_var)
        self.grade_var = tk.StringVar()
        self.grade_label = ttk.Label(
            self.entry_frame, text='Grade (%)', font='georgia, 12')
        self.grade_entry = ttk.Entry(
            self.entry_frame, textvariable=self.grade_var)
        self.worth_var = tk.StringVar()
        self.worth_label = ttk.Label(
            self.entry_frame, text='Worth (%)', font='georgia, 12')
        self.worth_entry = ttk.Entry(
            self.entry_frame, textvariable=self.worth_var)
        self.name_label.grid(column=0, row=0, sticky=tk.E)
        self.name_entry.grid(column=1, row=0, sticky=tk.EW)
        self.grade_label.grid(column=2, row=0, sticky=tk.E)
        self.grade_entry.grid(column=3, row=0, sticky=tk.EW)
        self.worth_label.grid(column=4, row=0, sticky=tk.E)
        self.worth_entry.grid(column=5, row=0, sticky=tk.EW)

        # Add description field
        self.description_label = ttk.Label(
            self, text="Description:", font='Georgia, 12')
        self.description_text = tk.Text(self, width=50, height=5)
        self.description_label.grid(
            column=0, columnspan=4, row=2, sticky=tk.SW, pady=(10, 0))
        self.description_text.grid(
            column=0, columnspan=4, row=3, sticky=tk.NSEW, padx=20, pady=10)

        # Add "remove" button
        self.remove_button = ttk.Button(
            self, text='Remove', command=self.remove_self)
        self.remove_button.grid(
            column=4, row=0, rowspan=4, sticky=tk.NSEW, padx=(20, 0))

        # Fill fields if course/deliverable is being edited
        if self.deliverable is not None:
            self.name_var.set(self.deliverable.name)
            self.grade_var.set(self.deliverable.grade)
            self.worth_var.set(self.deliverable.weight)
            self.description_text.insert("1.0", self.deliverable.description)

    def remove_self(self):
        self.pack_forget()
        self.winfo_toplevel().graded_deliverables.remove(self)
        self.destroy()


class DeliverablePopup(tk.Toplevel):
    def __init__(self, controller, parent, course, deliverable=None):
        super().__init__(parent)
        self.controller = controller
        self.parent = parent
        self.course = course
        self.deliverable = deliverable

        # makes all other windows unresponsive until this one is closed.
        self.grab_set()

        # Set window geometry to 720x480, centered on the screen
        self.wm_geometry(get_geometry_centered(self, 720, 480))
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Set window title based on whether course is being created or edited
        if self.deliverable is None:
            self.wm_title('Create deliverable')
            self.title_text = 'Create deliverable'
        else:
            self.wm_title('Edit deliverable')
            self.title_text = 'Edit deliverable'

        # Prevent user from resizing window
        # self.wm_resizable(False, False)

        # Set up window's grid
        self.columnconfigure(index=0, weight=1)
        self.columnconfigure(index=1, weight=1)
        self.rowconfigure(index=0, weight=1)
        self.rowconfigure(index=1, weight=1)
        self.rowconfigure(index=2, weight=1)

        # Add title label
        self.title_label = ttk.Label(
            self, text=self.title_text, font='Georgia, 20')
        self.title_label.grid(column=0, row=0, sticky=tk.SW)

        # Configure canvas and scroll frame
        self.canvas_frame = tk.Frame(self)
        self.canvas_frame.grid(column=0, columnspan=2, row=1, sticky=tk.NSEW)
        self.canvas = tk.Canvas(self.canvas_frame)
        self.canvas.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        self.scroll_frame = tk.Frame(self.canvas)
        self.scroll_frame.columnconfigure(index=0, weight=1)
        self.scroll_frame.columnconfigure(index=1, weight=1)
        self.scroll_frame.columnconfigure(index=2, weight=1)
        self.scroll_frame.columnconfigure(index=3, weight=1)
        self.scroll_frame.columnconfigure(index=4, weight=1)
        self.scroll_frame.rowconfigure(index=0, weight=1)
        self.scroll_frame.rowconfigure(index=1, weight=1)
        self.scroll_frame.rowconfigure(index=2, weight=1)
        self.scroll_frame.rowconfigure(index=3, weight=1)
        self.scroll_frame.rowconfigure(index=4, weight=1)
        self.scroll_frame.rowconfigure(index=5, weight=1)
        self.scroll_frame.rowconfigure(index=6, weight=1)
        self.canvas.create_window(0, 0, window=self.scroll_frame, anchor=tk.NW)
        self.scroll_bar = ttk.Scrollbar(self.canvas_frame)
        self.scroll_bar.pack(fill=tk.Y, expand=True, side=tk.RIGHT)
        self.scroll_bar.config(command=self.canvas.yview)
        self.canvas.config(yscrollcommand=self.scroll_bar.set)

        # Configure name and worth entries
        self.name_var = tk.StringVar()
        self.name_label = ttk.Label(
            self.scroll_frame, text='Name', font='georgia, 12')
        self.name_entry = ttk.Entry(
            self.scroll_frame, textvariable=self.name_var)
        self.worth_var = tk.StringVar()
        self.worth_label = ttk.Label(
            self.scroll_frame, text='Worth (%)', font='georgia, 12')
        self.worth_entry = ttk.Entry(
            self.scroll_frame, textvariable=self.worth_var)
        self.name_label.grid(column=0, row=0, sticky=tk.E)
        self.name_entry.grid(column=1, row=0, sticky=tk.EW)
        self.worth_label.grid(column=2, row=0, sticky=tk.E)
        self.worth_entry.grid(column=3, row=0, sticky=tk.EW)

        # Add calendar picker for due date and time
        self.due_date_frame = tk.Frame(self.scroll_frame)
        self.due_date_frame.grid(column=0, columnspan=4, row=1, sticky=tk.NSEW)
        self.due_date_label = ttk.Label(
            self.due_date_frame, text='Due date: ', font='georgia, 12')
        self.due_date_label.pack(pady=10, side=tk.LEFT)
        self.due_date_entry = tkc.DateEntry(self.due_date_frame)
        self.due_date_entry.pack(side=tk.LEFT)
        self.due_time_label = ttk.Label(
            self.due_date_frame, text='Due time: ', font='georgia, 12')
        self.due_time_entry = tkp.SpinTimePickerOld(self.due_date_frame)
        self.due_time_entry.addAll(tkp.constants.HOURS12)
        self.due_time_entry.pack(side=tk.LEFT, padx=(10, 0))

        # Technically bad practice to alter these manually, but this class is too rigid as-is...
        self.due_time_hr = tk.StringVar(self, '11')
        self.due_time_min = tk.StringVar(self, '59')
        self.due_time_entry.period_var.set('p.m.')
        self.due_time_entry._12HrsTime.config(
            width=2, textvariable=self.due_time_hr)
        self.due_time_entry._minutes.config(
            width=2, textvariable=self.due_time_min)
        self.due_time_entry._period.config(width=4)

        # Add widgets for selecting the earliest date to start working on deliverable
        self.earliest_date_frame = tk.Frame(self.scroll_frame)
        self.earliest_date_frame.grid(
            column=0, columnspan=4, row=2, sticky=tk.NSEW)
        default_time_num = '7' if self.deliverable is None else str(
            self.deliverable.min_start)
        self.time_num = tk.StringVar(self, default_time_num)
        self.time_num_entry = ttk.Entry(
            self.earliest_date_frame, textvariable=self.time_num, width=2)
        self.dropdown_selection = tk.StringVar(self)
        self.dropdown_options = ('days', 'weeks')
        self.dropdown_menu = ttk.OptionMenu(self.earliest_date_frame, self.dropdown_selection, self.dropdown_options[0],
                                            *self.dropdown_options)
        self.earliest_date_label_0 = ttk.Label(self.earliest_date_frame, text="I can start working on this ",
                                               font='Georgia, 12')
        self.earliest_date_label_1 = ttk.Label(self.earliest_date_frame, text=" before the due date.",
                                               font='Georgia, 12')

        self.earliest_date_label_0.pack(side=tk.LEFT)
        self.time_num_entry.pack(side=tk.LEFT)
        self.dropdown_menu.pack(side=tk.LEFT)
        self.earliest_date_label_1.pack(side=tk.LEFT)

        # Checkbox for specifying required deliverable
        deliverable_required = False
        if self.deliverable and self.deliverable.required:
            deliverable_required = True
        self.required_deliverable_var = tk.IntVar(
            self, 1 if deliverable_required else 0)
        self.required_deliverable_frame = tk.Frame(self.scroll_frame)
        self.required_deliverable_frame.grid(
            column=0, columnspan=4, row=3, sticky=tk.NSEW)
        self.required_deliverable_checkbox = ttk.Checkbutton(
            self.required_deliverable_frame, text='This deliverable must be completed to pass the course.', variable=self.required_deliverable_var)

        self.required_deliverable_checkbox.pack(side=tk.LEFT)

        # Add time_needed field
        self.time_needed_frame = tk.Frame(self.scroll_frame)
        self.time_needed_frame.grid(
            column=0, columnspan=4, row=4, sticky=tk.NSEW)
        default_time_needed = '5' if self.deliverable is None else str(
            self.deliverable.time_needed)
        self.time_needed_num = tk.StringVar(self, default_time_needed)
        self.time_needed_num_entry = ttk.Entry(
            self.time_needed_frame, textvariable=self.time_needed_num, width=2)
        self.time_needed_label_0 = ttk.Label(self.time_needed_frame, text="I need at most ",
                                             font='Georgia, 12')
        self.time_needed_label_1 = ttk.Label(self.time_needed_frame, text=" hours to do this.",
                                             font='Georgia, 12')

        self.time_needed_label_0.pack(side=tk.LEFT)
        self.time_needed_num_entry.pack(side=tk.LEFT)
        self.time_needed_label_1.pack(side=tk.LEFT)

        # Add description field
        self.description_label = ttk.Label(
            self.scroll_frame, text="Description:", font='Georgia, 12')
        self.description_text = tk.Text(self.scroll_frame, width=50, height=5)
        self.description_label.grid(
            column=0, columnspan=4, row=5, sticky=tk.SW, pady=(10, 0))
        self.description_text.grid(
            column=0, columnspan=4, row=6, sticky=tk.NSEW, padx=20, pady=10)

        # Update canvas' scroll region
        self.canvas.config(scrollregion=(
            0, 0, 0, self.scroll_frame.winfo_reqheight()))

        # Cancel button
        self.cancel_button = ttk.Button(
            self, text='Cancel', command=self.on_closing)
        self.cancel_button.grid(
            column=0, row=2, sticky=tk.NSEW, padx=5, pady=5)

        # Create course button
        if self.deliverable is None:
            self.submit_text = 'Create deliverable'
            self.submit_command = self.create_deliverable
        else:
            self.submit_text = 'Update deliverable'
            self.submit_command = self.update_deliverable
        self.submit_button = ttk.Button(
            self, text=self.submit_text, command=self.submit_command)
        self.submit_button.grid(
            column=1, row=2, sticky=tk.NSEW, padx=5, pady=5)

        # Insert deliverable data if editing deliverable
        if self.deliverable is not None:
            self.name_var.set(self.deliverable.name)
            self.worth_var.set(self.deliverable.weight)
            self.due_date_entry.set_date(self.deliverable.due_date)
            self.description_text.insert('1.0', self.deliverable.description)

        # Update when window size changes
        self.bind('<Configure>', self.update_scroll_region)
        self.bind('<MouseWheel>', self.on_mousewheel)

    def update_scroll_region(self, event):
        self.canvas.config(scrollregion=(
            0, 0, 0, self.scroll_frame.winfo_height()))

    def on_closing(self):
        self.controller.popups.remove(self)
        self.controller.frames[0].update_courses()
        self.destroy()

    def on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), 'units')

    def create_deliverable(self):
        start_multiplier = 1 if self.dropdown_selection.get() == 'days' else 7
        min_start = int(self.time_num.get()) * start_multiplier
        time_needed = float(self.time_needed_num.get())
        new_deliverable = Deliverable(self.course,
                                      self.name_var.get(),
                                      float(self.worth_var.get()),
                                      self.description_text.get('1.0', tk.END),
                                      self.due_date_entry.get_date(),
                                      time_needed=time_needed,
                                      min_start=min_start,
                                      due_time=dt.time(hour=int(self.due_time_hr.get()), minute=int(
                                          self.due_time_min.get())),
                                      required=self.required_deliverable_var.get())
        self.course.add_incomplete_deliverable(deliverable=new_deliverable)
        self.on_closing()

    def update_deliverable(self):
        start_multiplier = 1 if self.dropdown_selection.get() == 'days' else 7
        min_start = int(self.time_num.get()) * start_multiplier
        time_needed = float(self.time_needed_num.get())
        index = self.course.incomplete_deliverables.index(self.deliverable)
        new_deliverable = Deliverable(self.course,
                                      self.name_var.get(),
                                      float(self.worth_var.get()),
                                      self.description_text.get('1.0', tk.END),
                                      self.due_date_entry.get_date(),
                                      time_needed=time_needed,
                                      min_start=min_start,
                                      due_time=dt.time(hour=int(self.due_time_hr.get()), minute=int(
                                          self.due_time_min.get())),
                                      required=self.required_deliverable_var.get())
        self.course.edit_incomplete_deliverable(
            index=index, changed_deliverable=new_deliverable)
        self.on_closing()


if __name__ == '__main__':
    root = MainGUI()
    root.mainloop()

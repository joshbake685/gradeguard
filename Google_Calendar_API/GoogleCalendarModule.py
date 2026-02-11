from __future__ import print_function

import datetime
from pathlib import Path
import time

import pytz
import os.path
import math
import threading
import numpy as np

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from Google_Calendar_API.Task_Scheduler.task_scheduler import *

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/calendar']


class GoogleCalendarManager:
    def __init__(self):
        self.creds = None
        self.excluded_cals = []
        # The file token.json stores the user's access and refresh tokens, and is
        # created automatically when the authorization flow completes for the first
        # time.

        os.chdir(Path(__file__).resolve().parent)
        if os.path.exists('./token.json'):
            self.creds = Credentials.from_authorized_user_file('./token.json',
                                                               SCOPES)
        # If there are no (valid) credentials available, let the user log in.
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                self.flow = InstalledAppFlow.from_client_secrets_file(
                    './credentials.json', SCOPES)
                self.creds = self.flow.run_local_server(port=0)
            # Save the credentials for the next run
            with open('./token.json', 'w') as token:
                token.write(self.creds.to_json())

    def get_all_calendars(self):
        result = []
        try:
            page_token = None
            service = build('calendar', 'v3', credentials=self.creds)
            while True:
                while True:
                    try:
                        calendar_list = service.calendarList().list(pageToken=page_token).execute()
                        break
                    except HttpError:
                        print("Encountered HttpError. Trying again in 5 seconds...")
                        time.sleep(5)
                for calendar_list_entry in calendar_list['items']:
                    result.append(calendar_list_entry['summary'])
                page_token = calendar_list.get('nextPageToken')
                if not page_token:
                    break
            return result

        except HttpError as error:
            print('An error occurred: %s' % error)

    def get_calendar_id(self, name):
        try:
            page_token = None
            service = build('calendar', 'v3', credentials=self.creds)
            while True:
                while True:
                    try:
                        calendar_list = service.calendarList().list(pageToken=page_token).execute()
                        break
                    except HttpError:
                        print("Encountered HttpError. Trying again in 5 seconds...")
                        time.sleep(5)
                for calendar_list_entry in calendar_list['items']:
                    if name == calendar_list_entry['summary']:
                        return calendar_list_entry['id']
                page_token = calendar_list.get('nextPageToken')
                if not page_token:
                    break
            return None

        except HttpError as error:
            print('An error occurred: %s' % error)

    def get_timezone(self):
        try:
            service = build('calendar', 'v3', credentials=self.creds)

            # get time zone of primary calendar
            while True:
                try:
                    calendar = service.calendars().get(calendarId='primary').execute()
                    break
                except HttpError:
                    print("Encountered HttpError. Trying again in 5 seconds...")
                    time.sleep(5)
            return calendar['timeZone']

        except HttpError as error:
            print('An error occurred: %s' % error)

    def create_calendar(self, name):
        try:
            service = build('calendar', 'v3', credentials=self.creds)

            # set new calendar's time zone to be same as primary calendar
            new_calendar = {
                'summary': name,
                'timeZone': self.get_timezone(),
                'colorId': 6
            }

            if self.get_calendar_id(name) == None:  # if calendar does not already exist
                while True:
                    try:
                        created_calendar = service.calendars().insert(body=new_calendar).execute()
                        break
                    except HttpError:
                        print("Encountered HttpError. Trying again in 5 seconds...")
                        time.sleep(5)
                print(f"Created calendar: {created_calendar['id']}")

        except HttpError as error:
            print('An error occurred: %s' % error)

    def create_event(self, calendar_name, event):
        service = build('calendar', 'v3', credentials=self.creds)
        calendar_id = 'primary' if calendar_name == None else self.get_calendar_id(calendar_name)
        while True:
            try:
                event = service.events().insert(calendarId=calendar_id, body=event).execute()
                return event
                break
            except HttpError:
                print("Encountered HttpError. Trying again in 5 seconds...")
                time.sleep(5)
    
    def update_event(self, calendar_name, event_id, updated_event):
        service = build('calendar', 'v3', credentials=self.creds)
        calendar_id = 'primary' if calendar_name is None else self.get_calendar_id(calendar_name)
        while True:
            try:
                # Use the events().update method to update the event
                updated_event = service.events().update(calendarId=calendar_id, eventId=event_id, body=updated_event).execute()
                return updated_event
                break
            except HttpError as e:
                print(f"Encountered HttpError: {e}. Trying again in 5 seconds...")
                time.sleep(5)


    def get_events_in_day(self, date_val, excluded_cals=[]):
        tz_info = pytz.timezone(self.get_timezone())
        min_datetime = datetime.datetime.combine(date_val, datetime.datetime.min.time(), tzinfo=tz_info).isoformat()
        max_datetime = datetime.datetime.combine(date_val, datetime.datetime.max.time(), tzinfo=tz_info).isoformat()
        cal_list = self.get_all_calendars()
        result = []

        try:
            service = build('calendar', 'v3', credentials=self.creds)
            for cal in cal_list:
                if cal not in excluded_cals:
                    cal_id = self.get_calendar_id(cal)
                    while True:
                        try:
                            events = service.events().list(calendarId=cal_id, timeMax=max_datetime,
                                                           timeMin=min_datetime, singleEvents=True).execute()
                            break
                        except HttpError:
                            print("Encountered HttpError. Trying again in 5 seconds...")
                            time.sleep(5)
                    for event in events['items']:
                        if 'dateTime' in event['start']:
                            result.append(event)
                            # Make sure same-day instances of recurring events are included
                            if 'recurringEventId' in event:
                                while True:
                                    try:
                                        recurring_events = service.events().instances(calendarId=cal_id,
                                                                                      eventId=event['recurringEventId'],
                                                                                      timeMax=datetime.datetime.combine(
                                                                                          date_val + datetime.timedelta(
                                                                                              days=1),
                                                                                          datetime.datetime.max.time()).isoformat() + 'Z',
                                                                                      timeMin=min_datetime).execute()
                                        break
                                    except HttpError:
                                        print("Encountered HttpError. Trying again in 5 seconds...")
                                        time.sleep(5)
                                for event_instance in recurring_events['items']:
                                    event_start_date = datetime.datetime.strptime(event_instance['start']['dateTime'],
                                                                                  '%Y-%m-%dT%H:%M:%S%z').date()
                                    event_end_date = datetime.datetime.strptime(event_instance['end']['dateTime'],
                                                                                '%Y-%m-%dT%H:%M:%S%z').date()
                                    if event_instance['id'] != event['id'] and (
                                            event_start_date == date_val or event_end_date == date_val):
                                        result.append(event_instance)
            return sorted(result,
                          key=lambda x: datetime.datetime.strptime(x['start']['dateTime'], '%Y-%m-%dT%H:%M:%S%z'))

        except HttpError as error:
            print('An error occurred: %s' % error)

    def get_events_in_range(self, start_date_val, end_date_val, excluded_cals=[]):
        tz_info = pytz.timezone(self.get_timezone())
        min_datetime = tz_info.localize(start_date_val)
        max_datetime = tz_info.localize(end_date_val)
        min_datetime_iso = min_datetime.isoformat()
        max_datetime_iso = max_datetime.isoformat()
        cal_list = self.get_all_calendars()
        result = []

        try:
            service = build('calendar', 'v3', credentials=self.creds)
            for cal in cal_list:
                if cal not in excluded_cals:
                    cal_id = self.get_calendar_id(cal)
                    while True:
                        try:
                            events = service.events().list(calendarId=cal_id, timeMax=max_datetime_iso,
                                                           timeMin=min_datetime_iso, singleEvents=True).execute()
                            break
                        except HttpError:
                            print("Encountered HttpError. Trying again in 5 seconds...")
                            time.sleep(5)
                    for event in events['items']:
                        if 'dateTime' in event['start']:
                            result.append(event)
                            # Make sure same-day instances of recurring events are included
                            if 'recurringEventId' in event:
                                while True:
                                    try:
                                        recurring_events = service.events().instances(calendarId=cal_id,
                                                                                      eventId=event['recurringEventId'],
                                                                                      timeMax=(
                                                                                              max_datetime + datetime.timedelta(
                                                                                          days=1)).isoformat(),
                                                                                      timeMin=min_datetime_iso).execute()
                                        break
                                    except HttpError:
                                        print("Encountered HttpError. Trying again in 5 seconds...")
                                        time.sleep(5)
                                for event_instance in recurring_events['items']:
                                    event_start_date = datetime.datetime.strptime(event_instance['start']['dateTime'],
                                                                                  '%Y-%m-%dT%H:%M:%S%z')
                                    event_end_date = datetime.datetime.strptime(event_instance['end']['dateTime'],
                                                                                '%Y-%m-%dT%H:%M:%S%z')
                                    if event_instance['id'] != event['id'] and (
                                            event_start_date <= max_datetime and min_datetime <= event_end_date):
                                        result.append(event_instance)
            return sorted(result,
                          key=lambda x: datetime.datetime.strptime(x['start']['dateTime'], '%Y-%m-%dT%H:%M:%S%z'))

        except HttpError as error:
            print('An error occurred: %s' % error)

    def map_events_to_bin_list(self, events_list):
        # 24*4=96 15-minute intervals in a day
        result = [0 for i in range(96)]
        day_to_map = datetime.datetime.strptime(events_list[-1]['start']['dateTime'], '%Y-%m-%dT%H:%M:%S%z').date()

        # Round each event's start/end times to the nearest 15 minutes (round such that span increases)
        for event in events_list:
            start_time = datetime.datetime.strptime(event['start']['dateTime'], '%Y-%m-%dT%H:%M:%S%z')
            end_time = datetime.datetime.strptime(event['end']['dateTime'], '%Y-%m-%dT%H:%M:%S%z')

            start_min = 15 * math.floor(start_time.minute / 15)
            start_time_hour = start_time.hour + 1 if start_min == 60 else start_time.hour
            start_time_minute = start_min if start_min != 60 else 0

            end_min = 15 * math.ceil(end_time.minute / 15)
            end_time_hour = end_time.hour + 1 if end_min == 60 else end_time.hour
            end_time_minute = end_min if end_min != 60 else 0

            # Map events to places in array
            start_index = 0 if start_time.date() != day_to_map else (start_time_hour * 4 * 15 + start_time_minute) // 15
            end_index = len(result) if end_time.date() != day_to_map else (
                                                                                  end_time_hour * 4 * 15 + end_time_minute) // 15

            for i in range(start_index, end_index):
                result[i] = 'R'

        return result

    def map_events_to_bin_list_range(self, events_list, start_date_val, end_date_val):
        # Base array size off time difference
        time_diff = end_date_val - start_date_val
        num_slots = math.ceil((time_diff.days * 24 * 60 + time_diff.seconds // 60) / 15)
        result = [0 for i in range(num_slots)]

        # Figure out what time start and end index represents
        tz_info = pytz.timezone(self.get_timezone())
        start_index_min = 15 * math.ceil(start_date_val.minute / 15)
        start_index_hour = start_date_val.hour + 1 if start_index_min == 60 else start_date_val.hour
        start_index_minute = start_index_min if start_index_min != 60 else 0
        start_index_date = tz_info.localize(datetime.datetime.combine(start_date_val.date(),
                                                                      datetime.time(hour=start_index_hour,
                                                                                    minute=start_index_minute,
                                                                                    second=0)))

        # Round each event's start/end times to the nearest 15 minutes (round such that span increases)
        for event in events_list:
            start_time = datetime.datetime.strptime(event['start']['dateTime'], '%Y-%m-%dT%H:%M:%S%z')
            end_time = datetime.datetime.strptime(event['end']['dateTime'], '%Y-%m-%dT%H:%M:%S%z')

            # check for overlap between time range represented by slot and event
            for i in range(len(result)):
                slot_start = start_index_date + datetime.timedelta(minutes=i * 15)
                slot_end = start_index_date + datetime.timedelta(minutes=(i + 1) * 15)
                if start_time < slot_end and slot_start < end_time:
                    result[i] = 'R'

        return result

    def fill_calendar_day(self, bin_list, day_dt):
        # Find and schedule gaps
        gap_start = False
        count = 0
        gap_list = []
        for i, val in enumerate(bin_list):
            if not gap_start and val == 0:
                gap_start = True
                count += 1
            elif gap_start and val != 0:
                gap_start = False
                gap_list.append(Gap(i - count, count, [3, 4], 2))
                count = 0
            elif gap_start and val == 0:
                count += 1

        # fill all gaps
        for gap in gap_list:
            sched = gap.schedule()

            # Create event in calendar
            self.create_calendar('GradeGuard study sessions')
            self.create_calendar('GradeGuard breaks')
            delta = 0
            for event in sched:
                if type(event).__name__ == 'study_event':
                    summary = 'Study session'
                    calendar_name = 'GradeGuard study sessions'
                else:
                    summary = 'Break'
                    calendar_name = 'GradeGuard breaks'

                color_id = 6 if type(event).__name__ == 'study_event' else 9
                start_time_raw_minutes = (gap.start_index + delta) * 15
                start_time = datetime.datetime.combine(day_dt, datetime.time(hour=start_time_raw_minutes // 60,
                                                                             minute=start_time_raw_minutes % 60,
                                                                             second=0))
                end_time = start_time + datetime.timedelta(minutes=event.length * 15)
                event_info = {
                    'summary': summary,
                    'start': {
                        'dateTime': start_time.isoformat(),
                        'timeZone': self.get_timezone(),
                    },
                    'end': {
                        'dateTime': end_time.isoformat(),
                        'timeZone': self.get_timezone(),
                    },
                    'colorId': color_id
                }
                self.create_event(calendar_name, event_info)
                delta += event.length

    def fill_calendar_range(self, start_dt, end_dt, excluded_cals=[]):
        # Find and schedule gaps
        events_list = self.get_events_in_range(start_dt, end_dt, excluded_cals=excluded_cals)
        bin_list = self.map_events_to_bin_list_range(events_list, start_dt, end_dt)
        gap_start = False
        count = 0
        gap_list = []
        for i, val in enumerate(bin_list):
            if not gap_start and val == 0:
                gap_start = True
                count += 1
            elif gap_start and val != 0:
                gap_start = False
                gap_list.append(Gap(i - count, count, [3, 4], 2))
                count = 0
            elif gap_start and val == 0:
                count += 1

        # Figure out what time start and end index represents
        tz_info = pytz.timezone(self.get_timezone())
        start_index_min = 15 * math.ceil(start_dt.minute / 15)
        start_index_hour = start_dt.hour + 1 if start_index_min == 60 else start_dt.hour
        start_index_minute = start_index_min if start_index_min != 60 else 0
        start_index_date = tz_info.localize(datetime.datetime.combine(start_dt.date(),
                                                                      datetime.time(hour=start_index_hour,
                                                                                    minute=start_index_minute,
                                                                                    second=0)))

        # fill all gaps
        for gap in gap_list:
            sched = gap.schedule()

            # Create event in calendar
            self.create_calendar('GradeGuard study sessions')
            self.create_calendar('GradeGuard breaks')
            delta = 0
            for event in sched:
                if type(event).__name__ == 'study_event':
                    summary = 'Study session'
                    calendar_name = 'GradeGuard study sessions'
                else:
                    summary = 'Break'
                    calendar_name = 'GradeGuard breaks'

                # color_id = 6 if type(event).__name__ == 'study_event' else 9
                start_time = start_index_date + datetime.timedelta(minutes=(gap.start_index + delta) * 15)
                end_time = start_time + datetime.timedelta(minutes=event.length * 15)
                event_info = {
                    'summary': summary,
                    'start': {
                        'dateTime': start_time.isoformat(),
                        'timeZone': self.get_timezone(),
                    },
                    'end': {
                        'dateTime': end_time.isoformat(),
                        'timeZone': self.get_timezone(),
                    },
                    'colorId': None,
                }
                self.create_event('Study Plan', event_info)
                delta += event.length

    def fill_calendar_range_parallel(self, start_dt, end_dt):
        # Find and schedule gaps
        resulting_events = []
        events_list = self.get_events_in_range(start_dt, end_dt, excluded_cals=self.excluded_cals)
        bin_list = self.map_events_to_bin_list_range(events_list, start_dt, end_dt)
        gap_start = False
        count = 0
        gap_list = []
        for i, val in enumerate(bin_list):
            if not gap_start and val == 0:
                gap_start = True
                count += 1
            elif gap_start and val != 0:
                gap_start = False
                gap_list.append(Gap(i - count, count, [3, 4], 2))
                count = 0
            elif gap_start and val == 0:
                count += 1

        # Figure out what time start and end index represents
        tz_info = pytz.timezone(self.get_timezone())
        start_index_min = 15 * math.ceil(start_dt.minute / 15)
        start_index_hour = start_dt.hour + 1 if start_index_min == 60 else start_dt.hour
        start_index_minute = start_index_min if start_index_min != 60 else 0
        start_index_date = tz_info.localize(datetime.datetime.combine(start_dt.date(),
                                                                      datetime.time(hour=start_index_hour,
                                                                                    minute=start_index_minute,
                                                                                    second=0)))

        # Create event in calendar
        self.create_calendar('GradeGuard study sessions')
        self.create_calendar('GradeGuard breaks')

        def event_thread_tasks(event_, gap, delta):
            if type(event_).__name__ == 'study_event':
                summary = 'Study session'
                calendar_name = 'GradeGuard study sessions'
            else:
                summary = 'Break'
                calendar_name = 'GradeGuard breaks'

            # color_id = 6 if type(event_).__name__ == 'study_event' else 9
            start_time = start_index_date + datetime.timedelta(minutes=(gap.start_index + delta) * 15)
            end_time = start_time + datetime.timedelta(minutes=event_.length * 15)
            event_info = {
                'summary': summary,
                'start': {
                    'dateTime': start_time.isoformat(),
                    'timeZone': self.get_timezone(),
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': self.get_timezone(),
                }
            }
            delta += event_.length
            while True:
                try:
                    resulting_event = self.create_event(calendar_name, event_info)
                    resulting_events.append(resulting_event)
                    break
                except HttpError:
                    print("Encountered HttpError. Trying again in 5 seconds...")
                    time.sleep(5)

        thread_list = []

        def gap_thread_tasks(gap_):
            sched = gap_.schedule()

            delta = 0
            for event_element in sched:
                new_event_thread = threading.Thread(target=event_thread_tasks, args=(event_element, gap_, delta))
                thread_list.append(new_event_thread)
                new_event_thread.start()
                delta += event_element.length

        for gap in gap_list:
            new_thread = threading.Thread(target=gap_thread_tasks, args=(gap,))
            thread_list.append(new_thread)
            new_thread.start()

        for thread_item in thread_list:
            thread_item.join()

        return resulting_events

    def delete_all_future_events(self):
        tz_info = pytz.timezone(self.get_timezone())
        current_time = tz_info.localize(datetime.datetime.now())
        try:
            service = build('calendar', 'v3', credentials=self.creds)
            cal_id_ss = self.get_calendar_id('GradeGuard study sessions')
            cal_id_br = self.get_calendar_id('GradeGuard breaks')

            # delete all future study sessions
            while True:
                try:
                    events = service.events().list(calendarId=cal_id_ss, timeMin=current_time.isoformat()).execute()
                    break
                except HttpError:
                    print("Encountered HttpError. Trying again in 5 seconds...")
                    time.sleep(5)
            for event in events['items']:
                while True:
                    try:
                        service.events().delete(calendarId=cal_id_ss, eventId=event['id']).execute()
                        break
                    except HttpError:
                        print("Encountered HttpError. Trying again in 5 seconds...")
                        time.sleep(5)

            # delete all future breaks
            while True:
                try:
                    events = service.events().list(calendarId=cal_id_br, timeMin=current_time.isoformat()).execute()
                    break
                except HttpError:
                    print("Encountered HttpError. Trying again in 5 seconds...")
                    time.sleep(5)
            for event in events['items']:
                while True:
                    try:
                        service.events().delete(calendarId=cal_id_br, eventId=event['id']).execute()
                        break
                    except HttpError:
                        print("Encountered HttpError. Trying again in 5 seconds...")
                        time.sleep(5)

        except HttpError as error:
            print('An error occurred: %s' % error)


def allocate_study_slots(num_slots, total_tasks):
    """
    Allocate study tasks to time slots such that the frequency of ones increases exponentially with time.

    Parameters:
        num_slots (int): Total number of available time slots.
        total_tasks (int): Total number of tasks to allocate.

    Returns:
        slots (ndarray): Array with 0s and 1s indicating assigned study tasks.
    """
    # Initialize slots with zeros
    slots = np.zeros(num_slots)

    # Generate exponential weights
    weights = np.exp(np.linspace(0, 1, num_slots))
    weights /= np.sum(weights)  # Normalize weights to sum to 1

    # Calculate the cumulative distribution function (CDF)
    cdf = np.cumsum(weights)
    
    # Generate linspace values starting slightly above 0 to avoid the first slot
    linspace_vals = np.linspace((cdf[0] + cdf[1])/2, 1, total_tasks)  # Start from 0.01 instead of 0
    task_indices = np.searchsorted(cdf, linspace_vals)

    for idx in task_indices:
        slots[idx-1] = 1  # Assign the task to the corresponding slot
    
    return slots

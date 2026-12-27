from __future__ import annotations
from abc import ABC, abstractmethod
import time as ctime
from datetime import datetime, timedelta
import polars as pl
from Exceptions import ErrorDataFrameXpath, ErrorUnsupportOperation
import logging

logger = logging.getLogger("comparator_logger")


class comparison():
    """
    The Context defines the interface of interest to clients.
    """

    def __init__(self, strategy: Strategy) -> None:
        """
        Usually, the Context accepts a strategy through the constructor, but
        also provides a setter to change it at runtime.
        """
        self._strategy = strategy

    @property
    def strategy(self) -> Strategy:
        """
        The Context maintains a reference to one of the Strategy objects. The
        Context does not know the concrete class of a strategy. It should work
        with all strategies via the Strategy interface.
        """
        return self._strategy

    @strategy.setter
    def strategy(self, strategy: Strategy) -> None:
        """
        Usually, the Context allows replacing a Strategy object at runtime.
        """
        self._strategy = strategy

    def run_comparison(self, **kwargs):
        """
        The Context delegates some work to the Strategy object instead of
        implementing multiple versions of the algorithm on its own.
        """
        logger.info(type(self._strategy))
        return self._strategy.compare(**kwargs)


class Strategy(ABC):
    """
    The Strategy interface declares operations common to all supported versions
    of some algorithm.

    The Context uses this interface to call the algorithm defined by Concrete
    Strategies.
    """

    @abstractmethod
    def compare(self, **kwargs):
        """This method will use to get delta of the data based on the implementation on the strategy refers and based on the mode.
        Raises:
            NoDeltaException : 
                Raised Error when the input configuration and router configuration are the same (No detla). 
            NotExistedOnTheDeviceException : 
                Raised Error when the input configuration is not part of the router configuration.
        """


class FlappingCheckComparisonStrategy(Strategy):
    
    def compare(self, **kwargs):
        condition = kwargs.get('condition', None)
        post_data = kwargs.get('post_data', None)
        main_obj = kwargs.get('main_obj', None)
        template_data = kwargs.get('template_data', None)
        condition_index = kwargs.get('condition_index', None)
        #log.info("Beginning of flapping check")
        reply = condition["Reply"]
        epochTime = ctime.time()
        if "u -> d" in str(post_data):
            today_date = datetime.now().strftime('%a %b %d %Y')
            now = datetime.now()
            current_time = now.strftime("%H:%M:%S.%f")[:-3]
            if condition["Flapping"]["last"] != None and condition["Flapping"]["Time_frame_in_minutes"] != None:
                #log.info("matching 1st condition")
                last_flapping={}
                for k,v in post_data[0]['Level'].items():
                    if len(v["log"][-1]) != 1:
                        last_flapping[k] = v["log"][-1]
                #log.info('Last flapping entry is: {}'.format(last_flapping))
                if not last_flapping:
                    last_output = reply["Affirmative"]
                else:
                    last_output = 'Last flapping entry is: {}'.format(str(last_flapping))

                today_flapping = {}
                for log_level, log_data in post_data[0]['Level'].items():
                    for days in log_data['log']:
                        if days['day'] == today_date:       # today found in data
                            if len(days) != 1:              # in case no flapping in this day
                                today_flapping[log_level] = days
                #log.info("today flapping is: {}".format(today_flapping))
                Time_frame_in_minutes = condition["Flapping"]["Time_frame_in_minutes"]
                time = datetime.now() - timedelta(hours=0, minutes=int(Time_frame_in_minutes))
                time_in_msec = time.strftime("%H:%M:%S.%f")[:-3]
                level_flapping = {}
                for level_number, devices_data in today_flapping.items():
                    level_flapping[level_number] = {}
                    for a, b in devices_data.items():
                        if a == 'day':
                            continue
                        else:
                            window_flapping = {}
                            if isinstance(b, dict):              # single interface inside device
                                if time_in_msec < b["time"] < current_time:
                                    window_flapping[a] = b
                                    level_flapping[level_number].update(window_flapping)
                            else:
                                for each_interface in b:        # multiple interfaces inside device
                                    if time_in_msec < each_interface["time"] < current_time:
                                        if a in window_flapping:
                                            window_flapping[a].append(each_interface)
                                            level_flapping[level_number].update(window_flapping)
                                        else:
                                            window_flapping[a] = [each_interface]
                                            level_flapping[level_number].update(window_flapping)
                #log.info('Flapping within last {} minutes is: {}'.format(Time_frame_in_minutes, level_flapping))

                ##Recurrence
                recurrence = int(condition["Flapping"]["Recurrence"])
                recurrence_flapping = {}
                for q, w in level_flapping.items():
                    recurrence_flapping[q] = {}
                    for t, u in w.items():
                        device_flapping = {}
                        intf_name = []
                        if isinstance(u, list):
                            for v in u:
                                intf_name.append(v.get("interface"))
                            recurrence_dict = {p:intf_name.count(p) for p in intf_name}
                            new_rec_dict = {}
                            for s, e in recurrence_dict.items():
                                if e >= recurrence:
                                    new_rec_dict[s] = e
                            if not new_rec_dict:
                                continue
                            else:
                                device_flapping[t] = [new_rec_dict]
                                recurrence_flapping[q].update(device_flapping)
                #log.info('Recurrence Flapping within last {} minutes is: {}'.format(Time_frame_in_minutes, recurrence_flapping))

                if not recurrence_flapping:             # in case today_flapping and level_flapping and recurrence_flapping are empty as now flapping today
                    rec_output = reply["Affirmative"]
                else:
                    final_flapping = {}
                    for every_level, its_data in recurrence_flapping.items():
                        if its_data:
                            final_flapping[every_level] = its_data
                    if not final_flapping:
                        rec_output = reply["Affirmative"]
                    else:
                        rec_output = 'Recurrence Flapping within last {} minutes is: {}'.format(Time_frame_in_minutes, str(final_flapping))

                main_obj.output = main_obj.output + reply["Negative"] + '\n' + last_output + '\n' + rec_output + '\n'
                if template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] not in main_obj.log_output:
                    main_obj.log_output = main_obj.log_output + template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] + '\n'
                main_obj.log_output = main_obj.log_output + 'con#' + str(condition_index) + '\n' + reply["Negative"] + '\n' + last_output + '\n' + rec_output + '\n'
                main_obj.json_output[template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"]][('con#' + str(condition_index))] = last_output + '\n' + rec_output + '\n'
                main_obj.cons.append(False)

            elif condition["Flapping"]["last"] != None and condition["Flapping"]["start_date"] != None:
                #log.info("matching 2nd condition")
                last_flapping={}
                for k,v in post_data[0]['Level'].items():
                    if len(v["log"][-1]) != 1:
                        last_flapping[k] = v["log"][-1]
                #log.info('Last flapping entry is: {}'.format(last_flapping))
                if not last_flapping:
                    last_output = reply["Affirmative"]
                else:
                    last_output = 'Last flapping entry is: {}'.format(str(last_flapping))

                start = datetime.strptime(condition["Flapping"]["start_date"], '%b %d %Y')
                end = datetime.strptime(condition["Flapping"]["end_date"], '%b %d %Y')
                days_flapping = {}
                for i, j in post_data[0]['Level'].items():
                    days_flapping_list = []
                    for log_date in j['log']:
                            if len(log_date) != 1:              # in case no flapping in this day
                                obj_log_date = datetime.strptime(log_date['day'], '%a %b %d %Y')
                                if start <= obj_log_date <= end:
                                    days_flapping_list.append(log_date)

                    days_flapping[i] = days_flapping_list
                #log.info('Flapping between {} and {} is: {}'.format(start, end, days_flapping))
                new_days_flapping = {}
                for every_level, its_data in days_flapping.items():
                    if its_data:
                        new_days_flapping[every_level] = its_data
                if not new_days_flapping:
                    days_output = reply["Affirmative"]
                else:
                    days_output = 'Flapping between {} and {} is: {}'.format(start, end, str(new_days_flapping)) + '\n'

                main_obj.output = main_obj.output + reply["Negative"] + '\n' + last_output + '\n' + days_output + '\n'
                if template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] not in main_obj.log_output:
                    main_obj.log_output = main_obj.log_output + template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] + '\n'
                main_obj.log_output = main_obj.log_output + 'con#' + str(condition_index) + '\n' + reply["Negative"] + '\n' + last_output + '\n' + days_output + '\n'
                main_obj.json_output[template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"]][('con#' + str(condition_index))] = last_output + '\n' + days_output + '\n'
                main_obj.cons.append(False)

            elif condition["Flapping"]["Time_frame_in_minutes"] != None and condition["Flapping"]["start_date"] != None:
                #log.info("matching 3rd condition")
                today_flapping = {}
                for log_level, log_data in post_data[0]['Level'].items():
                    for days in log_data['log']:
                        if days['day'] == today_date:       # today found in data
                            if len(days) != 1:              # in case no flapping in this day
                                today_flapping[log_level] = days
                #log.info("today flapping is: {}".format(today_flapping))
                Time_frame_in_minutes = condition["Flapping"]["Time_frame_in_minutes"]
                time = datetime.now() - timedelta(hours=0, minutes=int(Time_frame_in_minutes))
                time_in_msec = time.strftime("%H:%M:%S.%f")[:-3]
                level_flapping = {}
                for level_number, devices_data in today_flapping.items():
                    level_flapping[level_number] = {}
                    for a, b in devices_data.items():
                        if a == 'day':
                            continue
                        else:
                            window_flapping = {}
                            if isinstance(b, dict):              # single interface inside device
                                if time_in_msec < b["time"] < current_time:
                                    window_flapping[a] = b
                                    level_flapping[level_number].update(window_flapping)
                            else:
                                for each_interface in b:        # multiple interfaces inside device
                                    if time_in_msec < each_interface["time"] < current_time:
                                        if a in window_flapping:
                                            window_flapping[a].append(each_interface)
                                            level_flapping[level_number].update(window_flapping)
                                        else:
                                            window_flapping[a] = [each_interface]
                                            level_flapping[level_number].update(window_flapping)
                #log.info('Flapping within last {} minutes is: {}'.format(Time_frame_in_minutes, level_flapping))

                ##Recurrence
                recurrence = int(condition["Flapping"]["Recurrence"])
                recurrence_flapping = {}
                for q, w in level_flapping.items():
                    recurrence_flapping[q] = {}
                    for t, u in w.items():
                        device_flapping = {}
                        intf_name = []
                        if isinstance(u, list):
                            for v in u:
                                intf_name.append(v.get("interface"))
                            recurrence_dict = {p:intf_name.count(p) for p in intf_name}
                            new_rec_dict = {}
                            for s, e in recurrence_dict.items():
                                if e >= recurrence:
                                    new_rec_dict[s] = e
                            if not new_rec_dict:
                                continue
                            else:
                                device_flapping[t] = [new_rec_dict]
                                recurrence_flapping[q].update(device_flapping)
                #log.info('Recurrence Flapping within last {} minutes is: {}'.format(Time_frame_in_minutes, recurrence_flapping))
                if not recurrence_flapping:             # in case today_flapping and level_flapping and recurrence_flapping are empty as now flapping today
                    rec_output = reply["Affirmative"]
                else:
                    final_flapping = {}
                    for every_level, its_data in recurrence_flapping.items():
                        if its_data:
                            final_flapping[every_level] = its_data
                    if not final_flapping:
                        rec_output = reply["Affirmative"]
                    else:
                        rec_output = 'Recurrence Flapping within last {} minutes is: {}'.format(Time_frame_in_minutes, str(final_flapping))

                start = datetime.strptime(condition["Flapping"]["start_date"], '%b %d %Y')
                end = datetime.strptime(condition["Flapping"]["end_date"], '%b %d %Y')
                days_flapping = {}
                for i, j in post_data[0]['Level'].items():
                    days_flapping_list = []
                    for log_date in j['log']:
                            if len(log_date) != 1:              # in case no flapping in this day
                                obj_log_date = datetime.strptime(log_date['day'], '%a %b %d %Y')
                                if start <= obj_log_date <= end:
                                    days_flapping_list.append(log_date)

                    days_flapping[i] = days_flapping_list
                #log.info('Flapping between {} and {} is: {}'.format(start, end, days_flapping))
                new_days_flapping = {}
                for every_level, its_data in days_flapping.items():
                    if its_data:
                        new_days_flapping[every_level] = its_data
                if not new_days_flapping:
                    days_output = reply["Affirmative"]
                else:
                    days_output = 'Flapping between {} and {} is: {}'.format(start, end, str(new_days_flapping)) + '\n'

                if rec_output == days_output:
                    main_obj.output = main_obj.output + '\n' + rec_output + '\n' + days_output + '\n'
                    main_obj.cons.append(True)
                else:
                    main_obj.output = main_obj.output + reply["Negative"] + '\n' + rec_output + '\n' + days_output + '\n'
                    if template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] not in main_obj.log_output:
                        main_obj.log_output = main_obj.log_output + template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] + '\n'
                    main_obj.log_output = main_obj.log_output + 'con#' + str(condition_index) + '\n' + reply["Negative"] + '\n' + rec_output + '\n' + days_output + '\n'
                    main_obj.json_output[template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"]][('con#' + str(condition_index))] = rec_output + '\n' + days_output + '\n'
                    main_obj.cons.append(False)

            elif condition["Flapping"]["last"] != None:
                #log.info("matching 4th condition")
                last_flapping={}
                for k,v in post_data[0]['Level'].items():
                    if len(v["log"][-1]) != 1:
                        last_flapping[k] = v["log"][-1]
                #log.info('Last flapping entry is: {}'.format(last_flapping))

                if not last_flapping:
                    main_obj.output = main_obj.output + reply["Affirmative"] + '\n'
                    main_obj.cons.append(True)
                else:
                    main_obj.output = main_obj.output + reply["Negative"] + '\n' + 'Last flapping entry is: {}'.format(str(last_flapping)) + '\n'
                    if template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] not in main_obj.log_output:
                        main_obj.log_output = main_obj.log_output + template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] + '\n'
                    main_obj.log_output = main_obj.log_output + 'con#' + str(condition_index) + '\n' + reply["Negative"] + '\n' + 'Last flapping entry is: {}'.format(str(last_flapping))
                    main_obj.json_output[template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"]][('con#' + str(condition_index))] = reply["Negative"] + '\n' + 'Last flapping entry is: {}'.format(str(last_flapping))
                    main_obj.cons.append(False)

            elif condition["Flapping"]["Time_frame_in_minutes"] != None:
                #log.info("matching 5th condition")
                today_flapping = {}
                for log_level, log_data in post_data[0]['Level'].items():
                    if log_data:               # to match only the level that has data, in case any level is empty, e.g. "1": {}
                        for days in log_data['log']:
                            #if days['day'] == today_date:       # today found in data
                            if len(days) != 1:              # in case no flapping in this day
                                if log_level not in today_flapping:
                                    today_flapping[log_level] = [days]
                                else:
                                    li = today_flapping.get(log_level)
                                    li.append(days)
                                    today_flapping[log_level] = li
                #log.info("today flapping is: {}".format(today_flapping))
                Time_frame_in_minutes = condition["Flapping"]["Time_frame_in_minutes"]
                epoch_time_start_flap = epochTime - (int(Time_frame_in_minutes) * 60)
                level_flapping = {}
                for level_number, devices_data in today_flapping.items():
                    day = ''
                    level_flapping[level_number] = {}
                    for index in range(0, len(devices_data)):
                        for a, b in devices_data[index].items():
                            if a == 'day':
                                day = b
                                continue
                            else:
                                window_flapping = {}
                                if isinstance(b, dict):              # single interface inside device
                                    interface_time = day + " " + b["time"]
                                    result = ctime.strptime(interface_time, "%a %b %d %Y %H:%M:%S.%f")
                                    interface_epoch_time = ctime.mktime(result)
                                    logger.info(epoch_time_start_flap < interface_epoch_time)
                                    logger.info(interface_epoch_time < epochTime)
                                    #if time_in_msec < b["time"] < current_time:
                                    if epoch_time_start_flap < interface_epoch_time < epochTime:
                                        window_flapping[a] = [b]
                                else:
                                    for each_interface in b:        # multiple interfaces inside device
                                        interface_time = day + " " + each_interface["time"]
                                        result = ctime.strptime(interface_time, "%a %b %d %Y %H:%M:%S.%f")
                                        interface_epoch_time= ctime.mktime(result)
                                        #if time_in_msec < each_interface["time"] < current_time:
                                        logger.info(epoch_time_start_flap < interface_epoch_time)
                                        logger.info(interface_epoch_time < epochTime)
                                        if epoch_time_start_flap < interface_epoch_time < epochTime:
                                            if a in window_flapping:
                                                window_flapping[a].append(each_interface)
                                                #level_flapping[level_number].update(window_flapping)
                                            else:
                                                window_flapping[a] = [each_interface]
                                                #level_flapping[level_number].update(window_flapping)
                                logger.info(len(window_flapping))
                                if a not in level_flapping[level_number] and len(window_flapping):
                                    level_flapping[level_number] = window_flapping
                                elif len(window_flapping):
                                    li = level_flapping.get(level_number).get(a)
                                    level_flapping[level_number][a] = li + window_flapping.get(a)
                    #log.info('Flapping within last {} minutes is: {}'.format(Time_frame_in_minutes, level_flapping))
                #log.info('Flapping within last {} minutes is: {}'.format(Time_frame_in_minutes, level_flapping))

                ##Recurrence
                recurrence = int(condition["Flapping"]["Recurrence"])
                recurrence_flapping = {}
                for q, w in level_flapping.items():
                    recurrence_flapping[q] = {}
                    for t, u in w.items():
                        device_flapping = {}
                        intf_name = []
                        if isinstance(u, list):
                            for v in u:
                                intf_name.append(v.get("interface"))
                            recurrence_dict = {p:intf_name.count(p) for p in intf_name}
                            new_rec_dict = {}
                            for s, e in recurrence_dict.items():
                                if e >= recurrence:
                                    new_rec_dict[s] = e
                            if not new_rec_dict:
                                continue
                            else:
                                device_flapping[t] = [new_rec_dict]
                                recurrence_flapping[q].update(device_flapping)
                #log.info('Recurrence Flapping within last {} minutes is: {}'.format(Time_frame_in_minutes, recurrence_flapping))

                if not recurrence_flapping:             # in case today_flapping and level_flapping and recurrence_flapping are empty as now flapping today
                    main_obj.output = main_obj.output + reply["Affirmative"] + '\n'
                    main_obj.cons.append(True)
                else:
                    negData = ''
                    for every_level, its_data in recurrence_flapping.items():
                        if its_data:
                            #final_flapping[every_level] = its_data
                            devName = list(its_data.keys())[0]
                            interfaces = list(its_data.get(devName)[0].keys())
                            dic = its_data.get(devName)[0]
                            for index in range(0, len(interfaces)):
                                negData = negData + 'Recurrence Flapping within last {} minutes for the level' \
                                                                                ' ({}), device name: {}, interface: {} --> {} '.format(Time_frame_in_minutes ,every_level ,devName ,interfaces[index] ,dic[interfaces[index]]) + '\n'
                    if negData == '':
                        main_obj.output = main_obj.output + reply["Affirmative"] + '\n'
                        main_obj.cons.append(True)
                    else:
                        main_obj.output = main_obj.output + reply["Negative"] + '\n' + negData
                        if template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] not in main_obj.log_output:
                            main_obj.log_output = main_obj.log_output + template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] + '\n'
                        main_obj.log_output = main_obj.log_output + 'con#' + str(condition_index) + '\n' + reply["Negative"] + '\n' + negData
                        main_obj.json_output[template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"]][('con#' + str(condition_index))] = reply["Negative"] + '\n' + negData
                        main_obj.cons.append(False)

            elif condition["Flapping"]["start_date"] != None:           # start_date and end_date in the format: "Dec 20 2023"
                #log.info("matching 6th condition")
                start = datetime.strptime(condition["Flapping"]["start_date"], '%b %d %Y')
                end = datetime.strptime(condition["Flapping"]["end_date"], '%b %d %Y')
                days_flapping = {}
                for i, j in post_data[0]['Level'].items():
                    days_flapping_list = []
                    for log_date in j['log']:
                            if len(log_date) != 1:              # in case no flapping in this day
                                obj_log_date = datetime.strptime(log_date['day'], '%a %b %d %Y')
                                if start <= obj_log_date <= end:
                                    days_flapping_list.append(log_date)
                    days_flapping[i] = days_flapping_list
                #log.info('Flapping between {} and {} is: {}'.format(start, end, days_flapping))
                new_days_flapping = {}
                for every_level, its_data in days_flapping.items():
                    if its_data:
                        new_days_flapping[every_level] = its_data
                if not new_days_flapping:
                    main_obj.output = main_obj.output + reply["Affirmative"] + '\n'
                    main_obj.cons.append(True)
                else:
                    main_obj.output = main_obj.output + reply["Negative"] + '\n' + 'Flapping between {} and {} is: {}'.format(start, end, str(new_days_flapping)) + '\n'
                    if template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] not in main_obj.log_output:
                        main_obj.log_output = main_obj.log_output + template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] + '\n'
                    main_obj.log_output = main_obj.log_output + 'con#' + str(condition_index) + '\n' + reply["Negative"] + '\n' + 'Flapping between {} and {} is: {}'.format(start, end, str(new_days_flapping))
                    main_obj.json_output[template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"]][('con#' + str(condition_index))] = reply["Negative"] + '\n' + 'Flapping between {} and {} is: {}'.format(start, end, str(new_days_flapping))
                    main_obj.cons.append(False)
            else:
                #log.info("No matched criteria for detecting flapping state")
                pass
        else:
            main_obj.output = main_obj.output + reply["Affirmative"] + '\n'
            main_obj.json_output[template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"]][('con#' + str(condition_index))] = reply["Affirmative"]
            main_obj.cons.append(True)
        #log.info("End of flapping check")

class IterateCompareComparisonStrategy(Strategy):
    
    def compare_equal_not_equal(self, prior_df, post_df, cobj, prior_comparison_cols, post_comparison_cols, operator):
        # post_df = post_df.with_columns(pl.lit('1').alias("test"))
                # log = cobj.join(prior_df, post_df, (cond_columns[0][1] + cond_columns[1][1]),
                #                 (cond_columns[0][1] + cond_columns[1][3]), 'left')
                # logger.info(f"prior vs post join result: {log}")
                # length = len(list(prior_df[cond_columns[0][1][0]]))
                # count = log.null_count()
                # post_df = post_df.drop('test')
                # if (count['test'][0] == 0 and condition["Operator"] == '=') or \
                #         (count['test'][0] == length and condition["Operator"] == '!='):
                #     return [reply["Affirmative"], True]
                # elif (count['test'][0] > 0 and condition["Operator"] == '=') or \
                #         (count['test'][0] != length and condition["Operator"] == '!='):
                #     if condition["Operator"] == '=':
                #         log = cobj.get_null(pl, log, ['test'])
                #     elif condition["Operator"] == '!=':
                #         log = cobj.get_not_null(pl, log, ['test'])
        post_df = post_df.with_columns(pl.lit('1').alias("test"))
        log = cobj.join(prior_df, post_df, prior_comparison_cols,
                        post_comparison_cols, 'left')
        logger.info(f"post vs prior join result: {log}")
        count = log.null_count()
        length = len(list(prior_df[post_comparison_cols[0]]))
        post_df = post_df.drop('test')
        if (count['test'][0] == 0 and operator == '=') or \
                (count['test'][0] == length and operator == '!='):
            return None, True
        elif (count['test'][0] > 0 and operator == '=') or \
                (count['test'][0] != length and operator == '!='):
            if operator == '=':
                log = cobj.get_null(pl, log, ['test'])
            elif operator == '!=':
                log = cobj.get_not_null(pl, log, ['test'])
            return log, False
        
    def compare_others_operator(self, prior_df, post_df, cobj, primary_comparison_cols, operator, prior_cols, post_cols):
        log = cobj.join(prior_df, post_df, primary_comparison_cols, primary_comparison_cols, 'left')
        logger.info(f"prior vs post join result: {log}")
        log = cobj.cast_type_columns(pl, log, prior_cols, pl.Int64)
        log = cobj.cast_type_columns(pl, log, post_cols, pl.Int64, '_right')
        cols = list(log.columns)
        prior_cols = list(prior_df.columns)
        post_cols = list(post_df.columns)
        expr = ''
        li = []
        for j in range(len(primary_comparison_cols), len(post_cols)):
            try:
                index = cols.index(post_cols[j] + '_right')
                expr = expr + '(pl.col("' + prior_cols[j] + '") ' + operator + \
                        ' pl.col("' + post_cols[j] + '_right")) &'
                li.append((post_cols[j] + '_right'))
            except:
                expr = expr + '(pl.col("' + prior_cols[j] + '") ' + operator + \
                        ' pl.col("' + post_cols[j] + '")) &'
                li.append(post_cols[j])
        log = cobj.check_columns_with_specific(pl, log, expr[:-1], 'test')
        log = log.filter(pl.col('test') == -1)
        log = log.drop(li)
        if len(log['test']) == 0:
            return None, True
        elif len(log['test']) > 0:
            return log, False
    
    def compare_ratio(self, prior_df, post_df, cobj, dfobj, primary_comparison_cols, operator, ratio, prior_cols, post_cols):
        res = cobj.join(prior_df, post_df, primary_comparison_cols, primary_comparison_cols, 'left')
        logger.info(f"prior vs post join result: {res}")
        res = cobj.cast_type_columns(pl, res, prior_cols, pl.Int64)
        res = cobj.cast_type_columns(pl, res, post_cols, pl.Int64, '_right')
        print(res)
        count = res.null_count()
        log = pl.DataFrame()
        if count[(post_cols[0] + '_right')][0] > 0:
            res = res.cast(pl.String)
            log = cobj.get_null(pl, res, [(post_cols[0] + '_right')])
            log = log.drop([(post_cols[0] + '_right')])
            log = log.with_columns(pl.col(prior_cols[0]).cast(pl.Int64, strict=False))
            res = cobj.get_not_null(pl, res, [(post_cols[0] + '_right')])
        print(res)
        print(log)
        res = res.with_columns(pl.col((post_cols[0] + '_right')).cast(pl.Int64, strict=False))
        res = res.with_columns(pl.col(prior_cols[0]).cast(pl.Int64, strict=False))
        calratio = list((res[prior_cols[0]] / res[(post_cols[0] + '_right')]) * 100)
        res = dfobj.add_column_to_df(pl, res, [calratio], ['calratio1'])
        res = res.with_columns(pl.when((pl.col(prior_cols[0]) == 0) &
                                        (pl.col((post_cols[0] + '_right')) == 0))
                                .then(100)
                                .otherwise(pl.col('calratio1'))
                                .alias('calratio2')
                                )
        expr = " res['calratio2']" + operator.replace('%','') \
                + ratio
        operes = list(eval(expr))
        res = dfobj.add_column_to_df(pl, res, [operes], ['operes'])
        res = res.filter(pl.col('operes') == False)
        print(res)
        res = res.drop(['calratio1', 'calratio2', 'operes', (post_cols[0] + '_right')])
        print(res)
        cols = list(res.columns)
        expr = {}
        for j in range(0, len(cols)):
            if cols[j] in log.columns:
                expr[cols[j]] = (list(log[cols[j]]) + list(res[cols[j]]))
            else:
                expr[cols[j]] = list(res[cols[j]])
        log = pl.DataFrame(expr)
        log = log.cast(pl.String)
        length = len(log[primary_comparison_cols[0]])
        if length == 0:
            return None, True
        elif length > 0:
            return log, False
    
    
    def compare(self, **kwargs):
        mobj = kwargs.get('mobj', None)
        dfobj = kwargs.get('dfobj', None)
        cobj = kwargs.get('cobj', None)
        condition = kwargs.get('condition', None)
        files = kwargs.get('files', None)
        check = kwargs.get('check', None)
        prior = kwargs.get('prior_data', None)
        post = kwargs.get('post_data', None)
        cond_columns = kwargs.get('cond_columns', None)
        Negative_bool = 0
        logger.info("start the main_iterate_compare function")
        condition["Pattern"][0] += '.'
        condition["Pattern"][1] += '.'
        if files[0] == check[0] and files[1] == check[1]:
            prior_log = None
            try:
                cond_columns[0][1] = mobj.check_condition_columns_with_df_columns(list(prior.columns), cond_columns[0][1])
                cond_columns[1][1] = mobj.check_condition_columns_with_df_columns(list(prior.columns), cond_columns[1][1])
                cond_columns[1][3] = mobj.check_condition_columns_with_df_columns(list(post.columns), cond_columns[1][3])
                prior_log = mobj.get_log_values(cond_columns[2][0], cond_columns[2][1], cond_columns[2][2], files[0])
                prior_log[1] = mobj.check_condition_columns_with_df_columns(list(prior.columns), prior_log[1])
            except Exception as e:
                raise ErrorDataFrameXpath(message=f"Error in the provided xpathes in this template or this attributes doesn't exist in the data frame.\n {e}")
            prior_columns = cond_columns[0][1] + cond_columns[1][1] + prior_log[1]
            prior_df = dfobj.extract_specific_columns(prior, prior_columns)
            prior_df = prior_df.unique(subset=list(prior_df.columns))
            prior_columns = cond_columns[0][0] + cond_columns[1][0] + prior_log[0]
            post_columns = cond_columns[0][1] + cond_columns[1][3]
            post_df = dfobj.extract_specific_columns(post, post_columns)
            post_df = post_df.unique(subset=list(post_df.columns))
            reply = condition["Reply"]
            if condition["Operator"] == '=' or condition["Operator"] == '!=':
                # post_df = post_df.with_columns(pl.lit('1').alias("test"))
                # log = cobj.join(prior_df, post_df, (cond_columns[0][1] + cond_columns[1][1]),
                #                 (cond_columns[0][1] + cond_columns[1][3]), 'left')
                # logger.info(f"prior vs post join result: {log}")
                # length = len(list(prior_df[cond_columns[0][1][0]]))
                # count = log.null_count()
                # post_df = post_df.drop('test')
                # if (count['test'][0] == 0 and condition["Operator"] == '=') or \
                #         (count['test'][0] == length and condition["Operator"] == '!='):
                #     return [reply["Affirmative"], True]
                # elif (count['test'][0] > 0 and condition["Operator"] == '=') or \
                #         (count['test'][0] != length and condition["Operator"] == '!='):
                #     if condition["Operator"] == '=':
                #         log = cobj.get_null(pl, log, ['test'])
                #     elif condition["Operator"] == '!=':
                #         log = cobj.get_not_null(pl, log, ['test'])
                log, bool = self.compare_equal_not_equal(prior_df, post_df, cobj, (cond_columns[0][1] + cond_columns[1][1]),
                                                         (cond_columns[0][1] + cond_columns[1][3]), condition["Operator"])
                if bool:
                    return [reply["Affirmative"], True]
                else:
                    Negative_bool = 1
            elif condition["Operator"] == '<' or condition["Operator"] == '<=' or \
                    condition["Operator"] == '>' or condition["Operator"] == '>=':
                # log = cobj.join(prior_df, post_df, cond_columns[0][1], cond_columns[0][1], 'left')
                # logger.info(f"prior vs post join result: {log}")
                # log = cobj.cast_type_columns(pl, log, cond_columns[1][1], pl.Int64)
                # log = cobj.cast_type_columns(pl, log, cond_columns[1][3], pl.Int64, '_right')
                # cols = list(log.columns)
                # prior_cols = list(prior_df.columns)
                # post_cols = list(post_df.columns)
                # expr = ''
                # li = []
                # for j in range(len(cond_columns[0][1]), len(post_cols)):
                #     try:
                #         index = cols.index(post_cols[j] + '_right')
                #         expr = expr + '(pl.col("' + prior_cols[j] + '") ' + condition["Operator"] + \
                #                ' pl.col("' + post_cols[j] + '_right")) &'
                #         li.append((post_cols[j] + '_right'))
                #     except:
                #         expr = expr + '(pl.col("' + prior_cols[j] + '") ' + condition["Operator"] + \
                #                ' pl.col("' + post_cols[j] + '")) &'
                #         li.append(post_cols[j])
                # log = cobj.check_columns_with_specific(pl, log, expr[:-1], 'test')
                # log = log.filter(pl.col('test') == -1)
                # log = log.drop(li)
                # if len(log['test']) == 0:
                #     return [reply["Affirmative"], True]
                # elif len(log['test']) > 0:
                #     Negative_bool = 1
                log, bool = self.compare_others_operator(prior_df, post_df, cobj, cond_columns[0][1],
                                                         condition["Operator"], cond_columns[1][1], cond_columns[1][3])
                if bool:
                    return [reply["Affirmative"], True]
                else:
                    Negative_bool = 1
            elif condition["Operator"] == '%<' or condition["Operator"] == '%>' or\
                    condition["Operator"] == '%<=' or condition["Operator"] == '%>=':
                # res = cobj.join(prior_df, post_df, cond_columns[0][1], cond_columns[0][1], 'left')
                # logger.info(f"prior vs post join result: {res}")
                # res = cobj.cast_type_columns(pl, res, cond_columns[1][1], pl.Int64)
                # res = cobj.cast_type_columns(pl, res, cond_columns[1][3], pl.Int64, '_right')
                # print(res)
                # count = res.null_count()
                # log = pl.DataFrame()
                # if count[(cond_columns[1][3][0] + '_right')][0] > 0:
                #     res = res.cast(pl.String)
                #     log = cobj.get_null(pl, res, [(cond_columns[1][3][0] + '_right')])
                #     log = log.drop([(cond_columns[1][3][0] + '_right')])
                #     log = log.with_columns(pl.col(cond_columns[1][1][0]).cast(pl.Int64, strict=False))
                #     res = cobj.get_not_null(pl, res, [(cond_columns[1][3][0] + '_right')])
                # print(res)
                # print(log)
                # res = res.with_columns(pl.col((cond_columns[1][3][0] + '_right')).cast(pl.Int64, strict=False))
                # res = res.with_columns(pl.col(cond_columns[1][1][0]).cast(pl.Int64, strict=False))
                # calratio = list((res[cond_columns[1][1][0]] / res[(cond_columns[1][3][0] + '_right')]) * 100)
                # res = dfobj.add_column_to_df(pl, res, [calratio], ['calratio1'])
                # res = res.with_columns(pl.when((pl.col(cond_columns[1][1][0]) == 0) &
                #                                (pl.col((cond_columns[1][3][0] + '_right')) == 0))
                #                         .then(100)
                #                         .otherwise(pl.col('calratio1'))
                #                         .alias('calratio2')
                #                        )
                # expr = " res['calratio2']" + condition["Operator"].replace('%','') \
                #        + condition["Ratio"]
                # operes = list(eval(expr))
                # res = dfobj.add_column_to_df(pl, res, [operes], ['operes'])
                # res = res.filter(pl.col('operes') == False)
                # print(res)
                # res = res.drop(['calratio1', 'calratio2', 'operes', (cond_columns[1][3][0] + '_right')])
                # print(res)
                # cols = list(res.columns)
                # expr = {}
                # for j in range(0, len(cols)):
                #     if cols[j] in log.columns:
                #         expr[cols[j]] = (list(log[cols[j]]) + list(res[cols[j]]))
                #     else:
                #         expr[cols[j]] = list(res[cols[j]])
                # log = pl.DataFrame(expr)
                # log = log.cast(pl.String)
                # length = len(log[cond_columns[0][1][0]])
                # if length == 0:
                #     return [reply["Affirmative"], True]
                # elif length > 0:
                #     Negative_bool = 1
                log, bool = self.compare_ratio(prior_df, post_df, cobj, dfobj, cond_columns[0][1], 
                                               condition["Operator"], condition["Ratio"], cond_columns[1][1], cond_columns[1][3])
                if bool:
                    return [reply["Affirmative"], True]
                else:
                    Negative_bool = 1
            if Negative_bool == 1:
                post_log = mobj.get_log_values(cond_columns[2][0], cond_columns[2][1], cond_columns[2][2], files[1])
                if len(post_log[0]) > 0:
                    post_log[1] = mobj.check_condition_columns_with_df_columns(list(post.columns), post_log[1])
                    post_columns = cond_columns[0][1] + cond_columns[1][3]
                    li = []
                    for j in range(0, len(post_log[1])):
                        try:
                            index = post_columns.index(post_log[1][j])
                        except:
                            li.append(post_log[0][j])
                            post_columns.append(post_log[1][j])
                    post_log[0] = li
                    post_cols = dfobj.extract_specific_columns(post, post_columns)
                    post_df = cobj.join(post_df, post_cols, post_df.columns, (cond_columns[0][1] + cond_columns[1][3]), 'left')
                keys = list(reply["Log"].keys())
                for key in keys:
                    if "$" in reply["Log"][key]:
                        reply["Log"][key] = key
                log = dfobj.rename_df_columns(log, prior_columns)
                post_columns = cond_columns[0][0] + cond_columns[1][2] + post_log[0]
                post_df = dfobj.rename_df_columns(post_df, post_columns)
                log = cobj.join(log, post_df, (cond_columns[0][0]), (cond_columns[0][0]), 'left')
                log = dfobj.model_the_output_table(pl, log, reply["Log"], prior_columns, post_columns)
                log = dfobj.delete_columns_from_df(log, keys)
                log = log.fill_null("NOT Found")
                log = dfobj.gather_columns_values(pl, log)
                log = log.unique(subset=list(log.columns))
                logger.info(f"Negative logs: {log}")
                return [reply["Negative"], False, log]
        elif files[0] == check[1] and files[1] == check[0]:
            post_log = None
            try:
                cond_columns[0][1] = mobj.check_condition_columns_with_df_columns(list(prior.columns), cond_columns[0][1])
                cond_columns[1][1] = mobj.check_condition_columns_with_df_columns(list(prior.columns), cond_columns[1][1])
                cond_columns[1][3] = mobj.check_condition_columns_with_df_columns(list(post.columns), cond_columns[1][3])
                prior_columns = cond_columns[0][1] + cond_columns[1][1]
                prior_df = dfobj.extract_specific_columns(prior, prior_columns)
                prior_df = prior_df.unique(subset=list(prior_df.columns))
                post_log = mobj.get_log_values(cond_columns[2][0], cond_columns[2][1], cond_columns[2][2], files[1])
                post_log[1] = mobj.check_condition_columns_with_df_columns(list(post.columns), post_log[1])
            except Exception as e:
                raise ErrorDataFrameXpath(message=f"Error in the provided xpathes in this template or this attributes doesn't exist in the data frame.\n {e}")
            post_columns = cond_columns[0][1] + cond_columns[1][3] + post_log[1]
            post_df = dfobj.extract_specific_columns(post, post_columns)
            post_df = post_df.unique(subset=list(post_df.columns))
            post_columns = cond_columns[0][0] + cond_columns[1][2] + post_log[0]
            reply = condition["Reply"]
            if condition["Operator"] == '=' or condition["Operator"] == '!=':
                # prior_df = prior_df.with_columns(pl.lit('1').alias("test"))
                # log = cobj.join(post_df, prior_df, (cond_columns[0][1] + cond_columns[1][3]),
                #                 (cond_columns[0][1] + cond_columns[1][1]), 'left')
                # logger.info(f"post vs prior join result: {log}")
                # count = log.null_count()
                # length = len(list(post_df[cond_columns[0][1][0]]))
                # prior_df = prior_df.drop('test')
                # if (count['test'][0] == 0 and condition["Operator"] == '=') or \
                #         (count['test'][0] == length and condition["Operator"] == '!='):
                #     return [reply["Affirmative"], True]
                # elif (count['test'][0] > 0 and condition["Operator"] == '=') or \
                #         (count['test'][0] != length and condition["Operator"] == '!='):
                #     if condition["Operator"] == '=':
                #         log = cobj.get_null(pl, log, ['test'])
                #     elif condition["Operator"] == '!=':
                #         log = cobj.get_not_null(pl, log, ['test'])
                #     Negative_bool = 1
                log, bool = self.compare_equal_not_equal(post_df, prior_df, cobj, (cond_columns[0][1] + cond_columns[1][3]),
                                                         (cond_columns[0][1] + cond_columns[1][1]), condition["Operator"])
                if bool:
                    return [reply["Affirmative"], True]
                else:
                    Negative_bool = 1
            elif condition["Operator"] == '<' or condition["Operator"] == '<=' or \
                    condition["Operator"] == '>' or condition["Operator"] == '>=':
                # log = cobj.join(post_df, prior_df, cond_columns[0][1], cond_columns[0][1], 'left')
                # logger.info(f"post vs prior join result: {log}")
                # log = cobj.cast_type_columns(pl, log, cond_columns[1][1], pl.Int32)
                # log = cobj.cast_type_columns(pl, log, cond_columns[1][3], pl.Int32, '_right')
                # cols = list(log.columns)
                # prior_cols = list(prior_df.columns)
                # post_cols = list(post_df.columns)
                # expr = ''
                # li = []
                # for j in range(len(cond_columns[0][1]), len(prior_cols)):
                #     try:
                #         index = cols.index(prior_cols[j] + '_right')
                #         expr = expr + '(pl.col("'+ post_cols[j] + '") ' + condition["Operator"] + \
                #                ' pl.col("' + prior_cols[j] + '_right")) &'
                #         li.append((prior_cols[j] + '_right'))
                #     except:
                #         expr = expr + '(pl.col("' + post_cols[j] + '") ' + condition["Operator"] + \
                #                ' pl.col("' + prior_cols[j] + '")) &'
                #         li.append(prior_cols[j])
                # log = cobj.check_columns_with_specific(pl, log, expr[:-1], 'test')
                # log = log.filter(pl.col('test') == -1)
                # log = log.drop(li)
                # if len(log['test']) == 0:
                #     return [reply["Affirmative"], True]
                # elif len(log['test']) > 0:
                #     Negative_bool = 1
                log, bool = self.compare_others_operator(post_df, prior_df, cobj, cond_columns[0][1],
                                                         condition["Operator"], cond_columns[1][3], cond_columns[1][1])
                if bool:
                    return [reply["Affirmative"], True]
                else:
                    Negative_bool = 1
            elif condition["Operator"] == '%<' or condition["Operator"] == '%>' or\
                    condition["Operator"] == '%<=' or condition["Operator"] == '%>=':
                # res = cobj.join(post_df, prior_df, cond_columns[0][1], cond_columns[0][1], 'left')
                # res = cobj.cast_type_columns(pl, res, cond_columns[1][1], pl.Int64)
                # res = cobj.cast_type_columns(pl, res, cond_columns[1][3], pl.Int64, '_right')
                # logger.info(f"post vs prior join result: {res}")
                # count = res.null_count()
                # log = pl.DataFrame()
                # if count[(cond_columns[1][1][0] + '_right')][0] > 0:
                #     res = res.cast(pl.String)
                #     log = cobj.get_null(pl, res, [(cond_columns[1][1][0] + '_right')])
                #     log = log.drop([(cond_columns[1][1][0] + '_right')])
                #     log = log.with_columns(pl.col(cond_columns[1][3][0]).cast(pl.Int64, strict=False))
                #     res = cobj.get_not_null(pl, res, [(cond_columns[1][1][0] + '_right')])
                # res = res.with_columns(pl.col((cond_columns[1][1][0] + '_right')).cast(pl.Int64, strict=False))
                # res = res.with_columns(pl.col(cond_columns[1][3][0]).cast(pl.Int64, strict=False))
                # calratio = list((res[cond_columns[1][3][0]] / res[(cond_columns[1][1][0] + '_right')]) * 100)
                # res = dfobj.add_column_to_df(pl, res, [calratio], ['calratio1'])
                # res = res.with_columns(pl.when((pl.col(cond_columns[1][3][0]) == 0) &
                #                                (pl.col((cond_columns[1][1][0] + '_right')) == 0))
                #                         .then(100)
                #                         .otherwise(pl.col('calratio1'))
                #                         .alias('calratio2')
                #                        )
                # expr = " res['calratio2']" + condition["Operator"].replace('%','') \
                #        + condition["Ratio"]
                # operes = list(eval(expr))
                # res = dfobj.add_column_to_df(pl, res, [operes], ['operes'])
                # res = res.filter(pl.col('operes') == False)
                # res = res.drop(['calratio1', 'calratio2', 'operes', (cond_columns[1][3][0] + '_right')])
                # cols = list(res.columns)
                # expr = {}
                # for j in range(0, len(cols)):
                #     if cols[j] in log.columns:
                #         expr[cols[j]] = (list(log[cols[j]]) + list(res[cols[j]]))
                #     else:
                #         expr[cols[j]] = list(res[cols[j]])
                # log = pl.DataFrame(expr)
                # length = len(log[cond_columns[0][1][0]])
                # log = log.cast(pl.String)
                # if length == 0:
                #     return [reply["Affirmative"], True]
                # elif length > 0:
                #     Negative_bool = 1
                log, bool = self.compare_ratio(post_df, prior_df, cobj, dfobj, cond_columns[0][1], 
                                               condition["Operator"], condition["Ratio"], cond_columns[1][3], cond_columns[1][1])
                if bool:
                    return [reply["Affirmative"], True]
                else:
                    Negative_bool = 1
            if Negative_bool == 1:
                prior_log = mobj.get_log_values(cond_columns[2][0], cond_columns[2][1], cond_columns[2][2], files[0])
                if len(prior_log[0]) > 0:
                    prior_log[1] = mobj.check_condition_columns_with_df_columns(list(prior.columns), prior_log[1])
                    prior_columns = cond_columns[0][1] + cond_columns[1][1]
                    li = []
                    for j in range(0, len(prior_log[1])):
                        try:
                            index = prior_columns.index(prior_log[1][j])
                        except:
                            li.append(prior_log[0][j])
                            prior_columns.append(prior_log[1][j])
                    prior_log[0] = li
                    prior_cols = dfobj.extract_specific_columns(prior, prior_columns)
                    prior_df = cobj.join(prior_df, prior_cols, prior_df.columns, (cond_columns[0][1] + cond_columns[1][1]), 'left')
                keys = list(reply["Log"].keys())
                for key in keys:
                    if "$" in reply["Log"][key]:
                        reply["Log"][key] = key
                log = dfobj.rename_df_columns(log, post_columns)
                prior_columns = cond_columns[0][0] + cond_columns[1][0] + prior_log[0]
                prior_df = dfobj.rename_df_columns(prior_df, prior_columns)
                log = cobj.join(log, prior_df, (cond_columns[0][0]), (cond_columns[0][0]), 'left')
                log = dfobj.model_the_output_table(pl, log, reply["Log"], prior_columns, post_columns)
                log = dfobj.delete_columns_from_df(log, keys)
                log = log.fill_null("NOT Found")
                log = dfobj.gather_columns_values(pl, log)
                log = log.unique(subset=list(log.columns))
                logger.info(f"Negative logs: {log}")
                return [reply["Negative"], False, log]
        elif files[0] == check[0] and check[1] == 'constant':
            if '%' in condition["Operator"]:
                ErrorUnsupportOperation(message=f"Ration Operation unsupported for comparison with constant")
            prior_log = None
            try:
                cond_columns[0][1] = mobj.check_condition_columns_with_df_columns(list(prior.columns), cond_columns[0][1])
                cond_columns[1][1] = mobj.check_condition_columns_with_df_columns(list(prior.columns), cond_columns[1][1])
                prior_log = mobj.get_log_values(cond_columns[2][0], cond_columns[2][1], cond_columns[2][2], files[0])
                prior_log[1] = mobj.check_condition_columns_with_df_columns(list(prior.columns), prior_log[1])
            except Exception as e:
                raise ErrorDataFrameXpath(message=f"Error in the provided xpathes in this template or this attributes doesn't exist in the data frame.\n {e}")
            prior_columns = cond_columns[0][1] + cond_columns[1][1] + prior_log[1]
            prior_df = dfobj.extract_specific_columns(prior, prior_columns)
            prior_df = prior_df.unique(subset=list(prior_df.columns))
            prior_columns = cond_columns[0][0] + cond_columns[1][0] + prior_log[0]
            # prior_df = cobj.cast_type_int(pl, prior_df, cond_columns[1][1])
            prior_df = dfobj.rename_df_columns(prior_df, prior_columns)
            if condition["Operator"] == '=':
                condition["Operator"] = '=='
            fil, rfil = '', ''
            li = []
            for j in range(0, len(cond_columns[1][3])):
                prior_df = cobj.check_specific_value(pl, prior_df, cond_columns[1][0][j], condition["Operator"], cond_columns[1][3][j],
                                                     (cond_columns[1][0][j] + '_val'))
                fil = fil + 'pl.col("' + (cond_columns[1][0][j] + '_val') + '") == 1 &'
                rfil = rfil + 'pl.col("' + (cond_columns[1][0][j] + '_val') + '") == -1 &'
                li.append((cond_columns[1][0][j] + '_val'))
            reply = condition["Reply"]
            print(prior_df)
            rev = prior_df.filter(eval(rfil[:-1])).cast(pl.String)
            rev = rev.drop(li)
            if len(rev[cond_columns[0][0][0]]) == 0:
                return [reply["Affirmative"], True]
            elif len(rev[cond_columns[0][0][0]]) > 0:
                keys = list(reply["Log"].keys())
                print(rev)
                rev = rev.fill_null("NOT Found")
                print(rev)
                for key in keys:
                    if "$" in reply["Log"][key]:
                        reply["Log"][key] = key
                rev = dfobj.model_the_output_table(pl, rev, reply["Log"], prior_columns, [])
                rev = dfobj.delete_columns_from_df(rev, keys)
                rev = dfobj.gather_columns_values(pl, rev)
                logger.info(f"Negative logs: {rev}")
                return [reply["Negative"], False, rev]
        elif files[1] == check[1] and check[0] == 'constant':
            if '%' in condition["Operator"]:
                ErrorUnsupportOperation(message=f"Ration Operation unsupported for comparison with constant")
            post_log = None
            try:
                cond_columns[0][1] = mobj.check_condition_columns_with_df_columns(list(post.columns), cond_columns[0][1])
                cond_columns[1][3] = mobj.check_condition_columns_with_df_columns(list(post.columns), cond_columns[1][3])
                post_log = mobj.get_log_values(cond_columns[2][0], cond_columns[2][1], cond_columns[2][2], files[1])
                post_log[1] = mobj.check_condition_columns_with_df_columns(list(post.columns), post_log[1])
            except Exception as e:
                raise ErrorDataFrameXpath(message=f"Error in the provided xpathes in this template or this attributes doesn't exist in the data frame.\n {e}")
            post_columns = cond_columns[0][1] + cond_columns[1][3] + post_log[1]
            post_df = dfobj.extract_specific_columns(post, post_columns)
            post_df = post_df.unique(subset=list(post_df.columns))
            post_columns = cond_columns[0][0] + cond_columns[1][2] + post_log[0]
            post_df = dfobj.rename_df_columns(post_df, post_columns)
            if condition["Operator"] == '=':
                condition["Operator"] = '=='
            elif condition["Operator"] == '>':
                condition["Operator"] = '<'
            elif condition["Operator"] == '>=':
                condition["Operator"] = '<='
            elif condition["Operator"] == '<':
                condition["Operator"] = '>'
            elif condition["Operator"] == '<=':
                condition["Operator"] = '>='
            fil, rfil = '', ''
            li = []
            for j in range(0, len(cond_columns[1][1])):
                post_df = cobj.check_specific_value(pl, post_df, cond_columns[1][2][j], condition["Operator"], cond_columns[1][1][j],
                                                    (cond_columns[1][2][j] + '_val'))
                fil = fil + 'pl.col("' + (cond_columns[1][2][j] + '_val') + '") == 1 &'
                rfil = rfil + 'pl.col("' + (cond_columns[1][2][j] + '_val') + '") == -1 &'
                li.append((cond_columns[1][2][j] + '_val'))
            reply = condition["Reply"]
            rev = post_df.filter(eval(rfil[:-1])).cast(pl.String)
            rev = rev.drop(li)
            if len(rev[cond_columns[0][0][0]]) == 0:
                return [reply["Affirmative"], True]
            elif len(rev[cond_columns[0][0][0]]) > 0:
                keys = list(reply["Log"].keys())
                rev = rev.fill_null("NOT Found")
                for key in keys:
                    if "$" in reply["Log"][key]:
                        reply["Log"][key] = key
                rev = dfobj.model_the_output_table(pl, rev, reply["Log"], post_columns, [])
                rev = dfobj.delete_columns_from_df(rev, keys)
                rev = dfobj.gather_columns_values(pl, rev)
                logger.info(f"Negative logs: {rev}")
                return [reply["Negative"], False, rev]

class IterateMatchComparisonStrategy(Strategy):
    
    def compare(self, **kwargs):
        mobj = kwargs.get('mobj', None)
        dfobj = kwargs.get('dfobj', None)
        cobj = kwargs.get('cobj', None)
        condition = kwargs.get('condition', None)
        check = kwargs.get('check', None)
        matchfile = kwargs.get('matchfile', None)
        cond_columns = kwargs.get('cond_columns', None)
        matchfile_log = None
        try:
            cond_columns[0][1] = mobj.check_condition_columns_with_df_columns(list(matchfile.columns), cond_columns[0][1])
            cond_columns[1][1] = mobj.check_condition_columns_with_df_columns(list(matchfile.columns), cond_columns[1][1])
            matchfile_log = mobj.get_log_values(cond_columns[2][0], cond_columns[2][1], cond_columns[2][2], check[0])
            matchfile_log[1] = mobj.check_condition_columns_with_df_columns(list(matchfile.columns), matchfile_log[1])
        except Exception as e:
                raise ErrorDataFrameXpath(message=f"Error in the provided xpathes in this template or this attributes doesn't exist in the data frame.\n {e}")
        matchfile_columns = cond_columns[0][1] + cond_columns[1][1] + matchfile_log[1]
        matchfile_df = dfobj.extract_specific_columns(matchfile, matchfile_columns)
        matchfile_df = matchfile_df.unique(subset=list(matchfile_df.columns))
        res = cobj.match_column_values_with_specific_regex(pl, matchfile_df, cond_columns[1][1][0], cond_columns[1][3][0])
        count = res.null_count()
        all_count = len(list(res['matches']))
        res = res.fill_null("NOT Found")
        reply = condition["Reply"]
        if (cond_columns[1][4] == 'all' and count['matches'][0] <= 0) or \
                (cond_columns[1][4] == 'one' and count['matches'][0] != all_count) or \
                (cond_columns[1][4] == 'none' and count['matches'][0] == all_count):
            return [reply["Affirmative"], True]
        else:
            matchfile_df = dfobj.add_column_to_df(pl, matchfile_df, [list(res['matches'])], ['matches'])
            if cond_columns[1][4] == 'none':
                log = matchfile_df.filter(pl.col('matches') != "NOT Found")
            else:
                log = matchfile_df.filter(pl.col('matches') == "NOT Found")
            log = cobj.join(log, matchfile, (cond_columns[0][1] + cond_columns[1][1]), (cond_columns[0][1] + cond_columns[1][1]), 'left')
            log_columns = cond_columns[0][0] + cond_columns[1][0] + matchfile_log[0]
            keys = list(reply["Log"].keys())
            for key in keys:
                if "$" in reply["Log"][key]:
                    reply["Log"][key] = key
            log = dfobj.rename_df_columns(log, log_columns)
            log = dfobj.model_the_output_table(pl, log, reply["Log"], log_columns, [])
            log = dfobj.delete_columns_from_df(log, keys)
            log = dfobj.gather_columns_values(pl, log)
            log = log.unique(subset=list(log.columns))
            logger.info(f"Negative logs: {log}")
            return [reply["Negative"], False, log]

class CompareComparisonStrategy(Strategy):
    
    def compare(self, **kwargs):
        robj = kwargs.get('robj', None)
        condition = kwargs.get('condition', None)
        check = kwargs.get('check', None)
        files = kwargs.get('files', None)
        prior_path = kwargs.get('prior_path', None)
        post_path = kwargs.get('post_path', None)
        
        robj.filepath = prior_path
        prior = robj.read_json()
        robj.filepath = post_path
        post = robj.read_json()
        
        com_dt_started = datetime.now()
        key1 = list(condition["Compare"][0].keys())
        key2 = list(condition["Compare"][1].keys())
        val1, val2 = '', ''
        if files[0] == check[0] and files[1] == check[1]:
            val1 = eval((condition["Compare"][0][key1[0]].replace(files[0], 'prior')))
            val2 = eval((condition["Compare"][1][key2[0]].replace(files[1], 'post')))
        elif files[0] == check[0] and check[1] == 'constant':
            val1 = eval((condition["Compare"][0][key1[0]].replace(files[0], 'prior')))
            val2 = (condition["Compare"][1][key2[0]])
        elif files[1] == check[1] and check[0] == 'constant':
            val1 = (condition["Compare"][0][key1[0]])
            val2 = eval((condition["Compare"][1][key2[0]].replace(files[1], 'post')))
        expr = ''
        if condition["Operator"] == '=':
            condition["Operator"] = '=='
        if files[0] == check[1] and files[1] == check[0]:
            expr = "str(val2)" + condition["Operator"] + "str(val1)"
        else:
            expr = "str(val1)" + condition["Operator"] + "str(val2)"
        reply = condition["Reply"]
        if eval(expr):
            return [reply["Affirmative"], True]
        else:
            # self.output = self.output + reply["Negative"] + '\n'
            # if template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] not in self.log_output:
            #     self.log_output = self.log_output + template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"] + '\n'
            # self.log_output = self.log_output + 'con#' + str(i) + '\n' + reply["Negative"] + '\n'
            # self.cons.append(False)
            keys = list(reply["Log"].keys())
            log = ''
            for key in keys:
                val = reply["Log"][key]
                if val == key1[0]:
                    log = log + str(val1) + ' '
                elif val == key2[0]:
                    log = log + str(val2) + ' '
                elif files[0] in val and '$' in val:
                    val = val.replace(("$" + files[0]), 'prior')
                    log = log + str(eval(val)) + ' '
                elif files[1] in val and '$' in val:
                    val = val.replace(("$" + files[1]), 'post')
                    log = log + str(eval(val)) + ' '
                else:
                    log = log + val + ' '
            logger.info(f"Negative logs: {log}")
            return [reply["Negative"], False, log]

class IterateFilterCompareComparisonStrategy(Strategy):
    
    def compare(self, **kwargs):
        mobj = kwargs.get('mobj', None)
        dfobj = kwargs.get('dfobj', None)
        cobj = kwargs.get('cobj', None)
        prior = kwargs.get('prior_data', None)
        post = kwargs.get('post_data', None)
        cond_columns = kwargs.get('cond_columns', None)
        try:
            cond_columns[0][1] = mobj.check_condition_columns_with_df_columns(list(prior.columns), cond_columns[0][1])
            cond_columns[1][1] = mobj.check_condition_columns_with_df_columns(list(prior.columns), cond_columns[1][1])
            cond_columns[1][3] = mobj.check_condition_columns_with_df_columns(list(post.columns), cond_columns[1][3])
            cond_columns[1][5] = mobj.check_condition_columns_with_df_columns(list(prior.columns), cond_columns[1][5])
        except Exception as e:
                raise ErrorDataFrameXpath(message=f"Error in the provided xpathes in this template or this attributes doesn't exist in the data frame.\n {e}")
        prior_res = cobj.match_column_values_with_specific_regex(pl, prior, cond_columns[1][5][0], cond_columns[1][7][0])
        post_res = cobj.match_column_values_with_specific_regex(pl, post, cond_columns[1][5][0], cond_columns[1][7][0])
        count = prior_res.null_count()
        prior_res = prior_res.fill_null("NOT Found")
        if count['matches'][0] > 0:
            prior_res = dfobj.add_column_to_df(pl, prior, [list(prior_res['matches'])], ['matches'])
            prior_res = prior_res.filter(pl.col('matches') != "NOT Found")
        else:
            prior_res = prior
        count = post_res.null_count()
        post_res = post_res.fill_null("NOT Found")
        if count['matches'][0] > 0:
            post_res = dfobj.add_column_to_df(pl, post, [list(post_res['matches'])], ['matches'])
            post_res = post_res.filter(pl.col('matches') != "NOT Found")
        else:
            post_res = post
        
        return [prior_res, post_res]

class FullyCompareComparisonStrategy(Strategy):
    
    def compare(self, **kwargs):
        mobj = kwargs.get('mobj', None)
        boolConfigText = kwargs.get('boolConfigText', None)
        cobj = kwargs.get('cobj', None)
        check = kwargs.get('check', None)
        files = kwargs.get('files', None)
        prior_data = kwargs.get('prior_data', None)
        post_data = kwargs.get('post_data', None)
        condition = kwargs.get('condition', None)
        
        res, sres = {}, []
        if boolConfigText == 0:
            if files[0] == check[0] and files[1] == check[1]:
                res = cobj.get_delta_config(prior_data, post_data)
                sres = mobj.remodeling_config_json_result(res, check[0], check[1], cobj, prior_data, post_data)
            elif files[0] == check[1] and files[1] == check[0]:
                res = cobj.get_delta_config(post_data, prior_data)
                sres = mobj.remodeling_config_json_result(res, check[1], check[0], cobj, post_data, prior_data)
        else:
            file1 = mobj.remodeling_text_config(prior_data).split('\n')
            file2 = mobj.remodeling_text_config(post_data).split('\n')
            if files[0] == check[0] and files[1] == check[1]:
                res = cobj.compare_text_config(file1, file2, check[0], check[1])
                sres.append(mobj.remodeling_config_text_result(res))
                sres.append(res)
            elif files[0] == check[1] and files[1] == check[0]:
                res = cobj.compare_text_config(file2, file1, check[1], check[0])
                sres.append(mobj.remodeling_config_text_result(res))
                sres.append(res)
        reply = condition["Reply"]
        if len(res) == 0:
            return [reply["Affirmative"], True]
        else:
            logger.info(f"Negative logs: {sres}")
            return [reply["Negative"], False, sres]
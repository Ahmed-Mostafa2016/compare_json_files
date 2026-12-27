from logger import *


from modeling import *
from comparator import *
from reader import *
from dataframeOperation import *
from conversion import *
from Exceptions import *
from comparison import *

import polars as pl
from datetime import datetime
from multiprocessing import Pool
import json
import os
import builtins
import logging 
import tracemalloc

logger = logging.getLogger("comparator_logger")


class main:
    output = ''
    log_output = ''
    json_output = {}
    cons = []

    def __init__(self, output, cons, log_output, json_output):
        self.output = output
        self.cons = cons
        self.log_output = log_output
        self.json_output = json_output

    def export_data(self, data, filename):
        f = open(filename, "w",encoding='utf-8')
        f.write(str(data))
        f.close()
    
    def fetch_conditions_columns(self, conditions, mobj, files):
        conditions_columns = []
        for condition in conditions:
            check = condition["Pattern"]
            if condition["Type"] == "Compare":
                 conditions_columns.append(condition)
            elif files[0] == check[0] and check[1] == 'constant':
                conditions_columns.append(mobj.get_condition_columns(condition, condition["Type"], 0, True))
            elif files[1] == check[1] and check[0] == 'constant':
                conditions_columns.append(mobj.get_condition_columns(condition, condition["Type"], 1, True))
            else:
                conditions_columns.append(mobj.get_condition_columns(condition, condition["Type"]))
            condition["Pattern"][0] = condition["Pattern"][0].replace('.','')
            condition["Pattern"][1] = condition["Pattern"][1].replace('.','')
        return conditions_columns

    def check_file_content(self, filedata, exceptiondesc):
        index = 'filedata'
        while True:
            if type(eval(index)) is dict:
                if eval(index):
                    return True
                else:
                    logger.error(exceptiondesc)
                    raise ErrorEmptyFile(message=exceptiondesc)
            elif type(eval(index)) is list:
                if len(eval(index)) == 1:
                    index += '[0]'
                elif len(eval(index)) > 0:
                    return True
                else:
                    logger.error(exceptiondesc)
                    raise ErrorEmptyFile(message=exceptiondesc)

    def handle_condition_result(self, result, condition_exception_bool, command, cond_index, comparisonType):
        if result is not None and not(condition_exception_bool):
            if len(result) == 2:
                self.output = self.output + result[0] + '\n'
                self.json_output[command][('con#' + str(cond_index))] = result[0]
                self.cons.append(result[1])
            elif len(result) == 3:
                self.output = self.output + result[0] + '\n'
                if command not in self.log_output:
                    self.log_output = self.log_output + command +'\n'
                self.log_output = self.log_output + 'con#' + str(cond_index) + '\n' + result[0] + '\n'
                json_res = result[0] + '\n'
                if isinstance(result[2], pl.DataFrame):
                    temp = None
                    if 'Log' in result[2].columns:
                        temp = result[2]['Log']
                    elif 'matches' in result[2].columns:
                        temp = result[2]['matches']
                    for log_line in list(temp):
                        self.output = self.output + str(log_line) + '\n'
                        self.log_output = self.log_output + str(log_line) + '\n'
                        json_res = json_res + str(log_line) + '\n'
                else:
                        if comparisonType == 'fully compare':
                            self.output = self.output + result[2][0] + '\n'
                            self.log_output = self.log_output + result[2][0] + '\n'
                            json_res = [json_res, result[2][1]]
                        else:
                            self.output = self.output + result[2] + '\n'
                            self.log_output = self.log_output + result[2] + '\n'
                            json_res = [json_res, result[2]]
                self.cons.append(result[1])
                self.json_output[command][('con#' + str(cond_index))] = json_res
                self.log_output = self.log_output + "-----------------------------------------------------------\n"

    @track_function_preformance
    def run_conversion(self, convert_obj, data):
        logger.info("inside the conversion function")
        rows = []
        if isinstance(data, list):
            def extract(obj):
                if isinstance(obj, dict):
                    rows.append(obj)
                elif isinstance(obj, list):
                    for x in obj:
                        extract(x)
            extract(data)
            data = rows
        result = convert_obj.flatten_json_full_path(data)
        anchor = convert_obj.choose_best_anchor(result)
        
        bool, temp = convert_obj.convert_listoflist(result)
        if bool:
            rows = convert_obj.convert_paths_to_rows(temp, ['iterator'])

        if anchor[0] is not None and not(bool):
            rows = convert_obj.convert_paths_to_rows(result, [anchor[0]['anchor']])

        while True:
            dic_small_norm_data = []
            for index, row in enumerate(rows):
                dic = row.copy()
                anchor_path = ''
                if "_row_path" in dic and "_anchor_name" in dic:
                    anchor_path = dic["_row_path"]
                    del dic["_row_path"]
                    del dic["_anchor_name"]
                dic = convert_obj.remove_anchor_from_keys(dic, anchor_path)
                anchor = convert_obj.choose_best_anchor(dic)
                bool, temp = convert_obj.convert_listoflist(dic)
                if bool:
                    dic = temp
                    rows = convert_obj.convert_paths_to_rows(dic, ['iterator'])
                if anchor[0] is None:
                    dic_small_norm_data.append(dic)
                    continue
                if anchor[0]['anchor'] == '':
                    dic_small_norm_data.append(dic)
                    continue
                rows_new_level = convert_obj.convert_paths_to_rows(dic, [anchor[0]['anchor']])
                
                exclude = []
                for key in dic.keys():
                    if anchor[0]['anchor'] in key:
                        exclude.append(key)
                
                dic_exclude = {key: val for key, val in dic.items() if key not in exclude}
                
                for row_l in rows_new_level:
                    row_l.update(dic_exclude)
                dic_small_norm_data += rows_new_level
            if  len(rows) == len(dic_small_norm_data) and anchor[0] is None:
                for index, dic in enumerate(dic_small_norm_data):
                    anchor_path = ''
                    if "_row_path" in dic and "_anchor_name" in dic:
                        anchor_path = dic["_row_path"]
                        del dic["_row_path"]
                        del dic["_anchor_name"]
                    dic_small_norm_data[index] = convert_obj.remove_anchor_from_keys(dic, anchor_path, True)
                rows = dic_small_norm_data
                break
            rows = dic_small_norm_data
        return rows

    @track_function_preformance
    def run(self, pathes):
        template = pathes[0]
        prior_path = pathes[1]
        post_path = pathes[2]
        logger.info("inside the run function")
        mobj = modeling()
        cobj = comparator()
        dfobj = dataframeOperation()
        convert_obj = conversion()
        template_data = {}
        fetched_columns, prior_data, post_data = None, None, None
        none_json_condition = False
        try:
            robj = reader(template)
            template_data = robj.read_json()
            conditions = template_data["CheckTemplate1"]["Conditions"]
            files = list(template_data["CheckTemplate1"]["Input"].keys())
            command = template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"]
            boolConfigText = 0
                
            try:
                if (template_data["CheckTemplate1"]["CommonAtributes"]["Configuration"]).lower() == 'text':
                    boolConfigText = 1
                    robj.filepath = prior_path
                    prior_data = robj.read_text()
                    robj.filepath = post_path
                    post_data = robj.read_text()
            except:
                robj.filepath = prior_path
                prior_data = robj.read_json()
                self.check_file_content(prior_data, "The Prior file is empty")
                robj.filepath = post_path
                post_data = robj.read_json()
                self.check_file_content(post_data, "The Post file is empty")
            try:
                fetched_columns = self.fetch_conditions_columns(conditions, mobj, files)
            except Exception as e:
                none_json_condition = True
                logger.info(f"This template is (fully compare or flapping check) comparison : {template} \n and this is the raised issue {e} \n Template conditions: {conditions}")
            
            if not(none_json_condition) and boolConfigText == 0:
                prior_data = pl.DataFrame(self.run_conversion(convert_obj, prior_data)).fill_null("NOT Found").cast(pl.String)
                post_data = pl.DataFrame(self.run_conversion(convert_obj, post_data)).fill_null("NOT Found").cast(pl.String)
            
            self.json_output[template_data["CheckTemplate1"]["CommonAtributes"]["ShowCommand"]] = {}
            comparison_strategy = None
            for i in range(0, len(conditions)):
                condition_exception_bool = False
                result = None
                check = (conditions[i]["Pattern"]).copy()
                comparisonType = conditions[i]["Type"].lower()
                cond_columns = None
                if not(none_json_condition):
                    cond_columns = fetched_columns[i]
                logger.info('con#' + str(i))
                logger.info(f"condition {i} type: {comparisonType}")
                self.json_output[command][('con#' + str(i))] = ''
                self.output = self.output + 'con#' + str(i) + '\n'
                try:
                    if comparisonType == "flapping check":
                        comparison_strategy = comparison(FlappingCheckComparisonStrategy())
                        result = comparison_strategy.run_comparison(condition=conditions[i], post_data=post_data, main_obj=self, template_data=template_data, condition_index=i)
                    if comparisonType == "iterate & compare":
                        comparison_strategy = comparison(IterateCompareComparisonStrategy())
                        result = comparison_strategy.run_comparison(mobj=mobj, dfobj=dfobj, cobj=cobj, condition=conditions[i], files=files,
                                                                                          check=check, prior_data=prior_data, post_data=post_data, cond_columns=cond_columns)
                    elif comparisonType == "iterate & match":
                        comparison_strategy = comparison(IterateMatchComparisonStrategy())
                        if files[0] == check[0]:
                            result = comparison_strategy.run_comparison(mobj=mobj, dfobj=dfobj, cobj=cobj, condition=conditions[i],
                                                                                          check=check, prior_data=prior_data, cond_columns=cond_columns)
                        else:
                            result = comparison_strategy.run_comparison(mobj=mobj, dfobj=dfobj, cobj=cobj, condition=conditions[i],
                                                                                          check=check, post_data=post_data, cond_columns=cond_columns)
                    elif comparisonType == "compare":
                        comparison_strategy = comparison(CompareComparisonStrategy())
                        result = comparison_strategy.run_comparison(robj=robj, condition=conditions[i], check=check, files=files, prior_path=prior_path, post_path=post_path)
                    elif comparisonType == "iterate & filter & compare":
                        comparison_strategy = comparison(IterateFilterCompareComparisonStrategy())
                        result = comparison_strategy.run_comparison(mobj=mobj, dfobj=dfobj, cobj=cobj, prior_data=prior_data, post_data=post_data, cond_columns=cond_columns)
                        print(result[0])
                        print(result[1])
                        comparison_strategy = comparison(IterateCompareComparisonStrategy())
                        result = comparison_strategy.run_comparison(mobj=mobj, dfobj=dfobj, cobj=cobj, condition=conditions[i], files=files,
                                                                                          check=check, prior_data=result[0], post_data=result[1], cond_columns=cond_columns)
                    elif comparisonType == "fully compare":
                        comparison_strategy = comparison(FullyCompareComparisonStrategy())
                        result = comparison_strategy.run_comparison(mobj=mobj, boolConfigText=boolConfigText, cobj=cobj, prior_data=prior_data, post_data=post_data, check=check, files=files, condition=conditions[i])
                except ErrorDataFrameXpath as e:
                    condition_exception_bool = True
                    logger.error(f"{e}")
                    self.output = self.output + str(e) + "\n"
                    self.log_output = self.log_output + str(e) + "\n"
                    self.json_output[command][('con#' + str(i))] = str(e)
                    self.cons.append(False)
                except KeyError as e:
                    condition_exception_bool = True
                    logger.error(f"{e}")
                    self.output = self.output + "This JSON key doesn't exist" + str(e) + "\n"
                    self.log_output = self.log_output + "This JSON key doesn't exist" + str(e) + "\n"
                    self.json_output[command][('con#' + str(i))] = "This JSON key doesn't exist" + str(e)
                    self.cons.append(False)
                except ErrorUnsupportOperation as e:
                    condition_exception_bool = True
                    logger.error(f"{e}")
                    self.output = self.output + str(e) + "\n"
                    self.log_output = self.log_output + str(e) + "\n"
                    self.json_output[command][('con#' + str(i))] = str(e)
                    self.cons.append(False)
                except Exception as e:
                    # you need to mention log for the unkown issues
                    condition_exception_bool = True
                    logger.error(f"Something is wrong, you need to check your template conditions based on this Error: \n {e}")
                    self.output = self.output + " Something is wrong, you need to check your template conditions based on this Error: \n" + str(e) + "\n"
                    self.log_output = self.log_output + " Something is wrong, you need to check your template conditions based on this Error: \n" + str(e) + "\n"
                    self.json_output[command][('con#' + str(i))] = "Something is wrong, you need to check your template conditions based on this Error: \n" + str(e)
                    self.cons.append(False)
                self.handle_condition_result(result, condition_exception_bool, command, i, comparisonType)
                self.output += "-----------------------------------------------------------------------------------------\n"
            logical_template = template_data["CheckTemplate1"]["Output"]["Rule"]
            logical_template = logical_template.replace('Conditions', 'self.cons')
            result_logical_template = eval(logical_template)
            self.output = self.output + "Total output = " + str(result_logical_template)
            logger.info(f"Logical condition result: {result_logical_template}")
        except ErrorEmptyFile as e:
            logger.error(f"Empty file Error: \n {e}")
            self.output = self.output + str(e) + "\n"
            self.log_output = self.log_output + str(e) + "\n"
            self.json_output[command] = str(e)
            result_logical_template = False
        except FileNotFoundError as e:
            # you need to mention log for the unkown issues
            logger.error(f"Error file doesn't exist: \n {e}")
            self.output = self.output + f"Error file doesn't exist: \n {e}" + str(e) + "\n"
            self.log_output = self.log_output + f"Error file doesn't exist: \n {e}" + str(e) + "\n"
            self.json_output[template] = f"Error file doesn't exist: \n {e}" + str(e)
            result_logical_template = False
        except Exception as e:
            logger.error(f"General Exception Error: \n {e}")
            self.output = self.output + "Something is wrong, you need to check your input data based on this Error: \n" + str(e) + "\n"
            self.log_output = self.log_output + "Something is wrong, you need to check your input data based on this Error: \n" + str(e) + "\n"
            self.json_output[command] = "Something is wrong, you need to check your input data based on this Error: \n" + str(e)
            result_logical_template = False
        return [self.output, result_logical_template, template, prior_path, post_path, self.log_output,self.json_output]




def cb_action(device_name, template_file, template_json, problem):
    builtins.my_global_decorator = track_function_preformance
    tracemalloc.start()
    setup_global_logging()
    logger.info("the comparison started")
    modobj = modeling()
    robj = reader('')
    data = ''
    try:
        if device_name is not None:
            robj.set_filepath(template_file)
            data = robj.read_json()
            robj.filepath = f"{data['CheckQueue']['TemplateFolderPath']}bulk_{device_name}.json"
            data = robj.read_json()
        elif template_file is not None and template_json is None:
            robj.filepath = template_file
            data = robj.read_json()
        elif (template_file is None and template_json is not None) or \
                (template_file is not None and template_json is not None):
            data = json.loads(template_json)
        else:
            logger.error("Bulk file and Bulk JSON are empty")
            raise Exception("Bulk file and Bulk JSON are empty")
    except json.JSONDecodeError as e:
        logger.error(f"JSON Parsing failed for your Bulk template input : {e.msg} \n Error at line {e.lineno}, column {e.colno}")
    # robj = reader(BulkFile)
    # data = robj.read_json()
    try:
        li = modobj.get_template_qeueu(data)
    except KeyError as e:
        raise ErrorBulkStructure(message=f"Make sure about the Bulk Structure and this is the issue: \n {e}")
    bulk_logic = ''
    res = '\n\n#####################################################################\n'
    log_res = '\n\n#####################################################################\n'
    json_res = {}
    c = len(li)
    dt_started = datetime.now()
    mobj = main('', [], '', {})
    # p = Pool(5)
    # results = p.map(mobj.run, li[1])
    # p.close()

    results = []
    for item in li[1]:
        logger.info(item)
        results.append(main('', [], '', {}).run(item))
    
    count_empty_files = 0
    for index, res_item in enumerate(results):
        Template_info = ('Template file:' + res_item[2] + ' ,Printout1:' + res_item[3] +
                        ' ,Printout2:' + res_item[4] + ' ,OutputPath:' + li[0] + '\n\n')
        res = res + Template_info +\
                str(res_item[0]) +\
                '\n###############################################################################################\n'
        if res_item[1] is False and "file is empty" in res_item[0]:
            count_empty_files += 1
            bulk_logic = bulk_logic + ' True and '
        else:
            bulk_logic = bulk_logic + str(res_item[1]) + ' and '
        if res_item[5] != '':
            log_res += Template_info
            log_res += res_item[5] +'\n###############################################################\n'
        key = list(res_item[6].keys())
        try:
            if key[0] not in json_res:
                json_res[key[0]] = [res_item[6][key[0]]]
            else:
                multi_res = json_res[key[0]]
                multi_res.append(res_item[6][key[0]])
                json_res[key[0]] = multi_res
        except:
            pass
    if count_empty_files == len(results):
        logic = False
    else:
        logic = eval(bulk_logic[:-5])
    res = "Bulk Output = " + str(logic) + res
    log_res = "Bulk Output = " + str(logic) + log_res
    json_res["Bulk Output"] = logic
    mobj.export_data(res, (li[0] + "Full_log.txt"))
    mobj.export_data(log_res, (li[0] + "problems.txt"))
    mobj.export_data(json.dumps(json_res), (li[0] + "Full_log.json"))
    if problem == "yes":
        message = log_res
    else:
        message = res
    if os.path.exists(f"{data['CheckQueue']['TemplateFolderPath']}bulk_{device_name}.json"):
        os.remove(f"{data['CheckQueue']['TemplateFolderPath']}bulk_{device_name}.json")
    dt_ended = datetime.now()
    logger.info(f"Total service ran time: {(dt_ended - dt_started).total_seconds()}")



cb_action(None, r'C:\Users\MostafaA11\Downloads\cisco_all\bulk.json', None, 'no')
cb_action(None, r'C:\Users\MostafaA11\Downloads\nokia_all\bulk.json', None, 'no')
cb_action(None, r'C:\Users\MostafaA11\Downloads\juniper_all\bulk.json', None, 'no')


current, peak = tracemalloc.get_traced_memory()

print(f"current memory utilization: {current / 10**6:.2f} Mib")
print(f"preak memory utilization: {peak / 10**6:.2f} Mib")
# mobj = main()
# mobj.run(r"/home/nsouser/ncs-run/packages/tb-comparator/inputfiles/template.json",r"/home/nsouser/ncs-run/packages/tb-comparator/inputfiles/prior.json",r"/home/nsouser/ncs-run/packages/tb-comparator/inputfiles/post.json")


# Press the green button in the gutter to run the script.
# if __name__ == '__main__':
#    print_hi('PyCharm')
#    mobj = main('', [], '', {})
#    mobj.run([r"C:\Users\MostafaA11\Downloads\com-tes\template-dis.json",
#             r"C:\Users\MostafaA11\Downloads\com-tes\10.13.35.135_DEVLD1CLR01\2026-08-13_10\PRE\pre-dis.json",
#             r"C:\Users\MostafaA11\Downloads\com-tes\10.13.35.135_DEVLD1CLR01\2026-08-13_10\POST\post-dis.json"])

# See PyCharm help at https://www.jetbrains.com/help/pycharm/

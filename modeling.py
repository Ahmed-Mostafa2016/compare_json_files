import re

class modeling:

    def get_condition_columns(self, condition, comparisontype, indx = -1, value=False):
        pattern = condition["Pattern"]
        if comparisontype == "Iterate & Compare" or comparisontype == "Iterate & Filter & Compare":
            pattern[0] = pattern[0] + '.'
            pattern[1] = pattern[1] + '.'
        elif comparisontype == "Iterate & Match":
            pattern[0] = pattern[0] + '.'
        iterate_li, iterate_keys = [], []
        iterate = condition["Iterate"]
        iterate_keys = list(iterate.keys())
        for i in range(0,len(iterate_keys)):
            temp = (iterate[iterate_keys[i]]).replace('][', '.')
            temp = temp.replace("'", "")
            temp = temp.replace('"', "")
            temp = temp.replace('[', '.')
            temp = temp.replace(']', '')
            if comparisontype == "Iterate & Compare":
                temp = temp.replace(pattern[0],'')
                temp = temp.replace(pattern[1],'')
            elif comparisontype == "Iterate & Match":
                temp = temp.replace(pattern[0],'')
            iterate_li.append(temp)
        compare_keys1, mcompare_keys1 = [], []
        compare_keys2, mcompare_keys2 = [], []
        compare_li1, mcompare_li1 = [], []
        compare_li2, mcompare_li2 = [], []
        directive = ''
        if comparisontype == "Iterate & Compare" or comparisontype == "Iterate & Filter & Compare":
            if not value:
                compare = condition["Compare"]
                compare_keys1 = list(compare[0].keys())
                for j in range(0,len(compare_keys1)):
                    temp = (compare[0][compare_keys1[j]]).replace('][', '.')
                    temp = temp.replace("'", "")
                    temp = temp.replace('"', "")
                    temp = temp.replace('[', '.')
                    temp = temp.replace(']', '')
                    temp = temp.replace(pattern[0],'')
                    temp = temp.replace(pattern[1],'')
                    compare_li1.append(temp)
                compare_keys2 = list(compare[1].keys())
                compare_li2 = compare_li1
            else:
                if indx == 0:
                    compare2 = condition["Compare"][1]
                    compare_keys2 = list(compare2.keys())
                    for i in compare_keys2:
                        compare_li2.append(compare2[i])
                    compare1 = condition["Compare"][indx]
                    compare_keys1 = list(compare1.keys())
                    for j in range(0,len(compare_keys1)):
                        temp = (compare1[compare_keys1[j]]).replace('][', '.')
                        temp = temp.replace("'", "")
                        temp = temp.replace('"', "")
                        temp = temp.replace('[', '.')
                        temp = temp.replace(']', '')
                        temp = temp.replace((pattern[0]+'.'),'')
                        temp = temp.replace((pattern[1]+'.'),'')
                        compare_li1.append(temp)
                elif indx == 1:
                    compare1 = condition["Compare"][0]
                    compare_keys1 = list(compare1.keys())
                    for i in compare_keys1:
                        compare_li1.append(compare1[i])
                    compare2 = condition["Compare"][indx]
                    compare_keys2 = list(compare2.keys())
                    for j in range(0, len(compare_keys2)):
                        temp = (compare2[compare_keys2[j]]).replace('][', '.')
                        temp = temp.replace("'", "")
                        temp = temp.replace('"', "")
                        temp = temp.replace('[', '.')
                        temp = temp.replace(']', '')
                        temp = temp.replace((pattern[0]+'.'),'')
                        temp = temp.replace((pattern[1]+'.'),'')
                        compare_li2.append(temp)
        if comparisontype == "Iterate & Match" or comparisontype == "Iterate & Filter & Compare":
            if comparisontype == "Iterate & Match":
                match = condition["Match"]
                directive = match[2]['Directive']
            else:
                match = condition["Filter"]
            mcompare_keys1 = list(match[0].keys())
            for j in range(0,len(mcompare_keys1)):
                    temp = (match[0][mcompare_keys1[j]]).replace('][', '.')
                    temp = temp.replace("'", "")
                    temp = temp.replace('"', "")
                    temp = temp.replace('[', '.')
                    temp = temp.replace(']', '')
                    temp = temp.replace(pattern[0],'')
                    mcompare_li1.append(temp)
            mcompare_keys2 = list(match[1].keys())
            for j in range(0,len(mcompare_keys2)):
                    mcompare_li2.append(match[1][mcompare_keys2[j]])
        if len(compare_keys1) == 0:
            compare_keys1 = mcompare_keys1
            compare_keys2 = mcompare_keys2
            compare_li1 = mcompare_li1
            compare_li2 = mcompare_li2
        log = condition["Reply"]["Log"]
        li = list(log.keys())
        log_keys = []
        log_val = []
        files_val = []
        for i in range(0, len(li)):
            temp = log[li[i]]
            if "$" in temp:
                log_keys.append(li[i])
                temp = temp.replace("'", "")
                temp = temp.replace('"', "")
                temp = temp.replace('][', '.')
                temp = temp.replace('[', '.')
                temp = temp.replace(']', '')
                t = temp.split('.')
                files_val.append(t[0].replace('$', ''))
                if comparisontype == "Iterate & Compare":
                    temp = temp.replace(pattern[0],'')
                    temp = temp.replace(pattern[1],'')
                elif comparisontype == "Iterate & Match":
                    temp = temp.replace(pattern[0],'')
                log_val.append(temp)
        if comparisontype == "Iterate & Filter & Compare":
            return [[iterate_keys, iterate_li], [compare_keys1, compare_li1, compare_keys2, compare_li2, mcompare_keys1, mcompare_li1, mcompare_keys2, mcompare_li2], [log_keys, log_val, files_val]]
        else:
            return [[iterate_keys, iterate_li], [compare_keys1, compare_li1, compare_keys2, compare_li2, directive], [log_keys, log_val, files_val]]

    def check_condition_columns_with_df_columns(self, dfcolumns, cols):
        for i in range(0, len(cols)):
            temp = cols[i].split('.')
            val = temp[len(temp) - 1]
            index = -1
            for j in range((len(temp) - 2), -1, -1):
                try:
                    index1 = dfcolumns.index(val)
                    index = index1
                    val = temp[j] + '.' + val
                except:
                    val = temp[j] + '.' + val
                    continue
            if index != -1:
                cols[i] = dfcolumns[index]
        return cols

    def get_log_values(self, log_keys, log_columnnames, log_filenames, val):
        likey = []
        lival = []
        try:
            for i in range(0, len(log_filenames)):
                if log_filenames[i] == val:
                    likey.append(log_keys[i])
                    lival.append(log_columnnames[i])
            return [likey, lival]
        except:
            return []

    def get_template_qeueu(self,data):
        li = list(data['CheckQueue']['Package'])
        tub = ()
        output = data['CheckQueue']['OutputPath']
        for i in range(0,len(li)):
            x = [data['CheckQueue']['TemplateFolderPath'] + li[i]['Template'],
                 data['CheckQueue']['PrintoutFolderPath1'] + li[i]['Printout1'],
                 data['CheckQueue']['PrintoutFolderPath2'] + li[i]['Printout2']]
            tub = tub + (x,)
        return [output, tub]

    def remodeling_config_json_result(self, res, filename1, filename2, comparatorobj, filedata1, filedata2):
        keys = list(res.keys())
        newdic = {(filename2 + "-change_configuration_added"): [], filename1 + "-change_configuration_removed": [],
                "Changes": {}}
        sres = ''
        for i in range(0, len(keys)):
            key = ''
            if 'add' in keys[i]:
                key = filename2 + "-change_configuration_added"
            elif 'remove' in keys[i]:
                key = filename1 + "-change_configuration_removed"
            elif 'change' in keys[i]:
                key = "Changes"
            items = res.get(keys[i])
            if isinstance(items.items, list):
                li = []
                for j in range(0, len(items)):
                    li.append((((items[j]).replace('][', '.')).replace('[', '.')).replace(']', ''))
                if key not in newdic:
                    newdic[key] = li
                else:
                    temp = newdic.get(key)
                    temp.append(li)
                    newdic[key] = temp
            else:
                ckeys = list(items.keys())
                dic = {}
                bool = 0
                for j in range(0, len(ckeys)):
                    ckey = (((ckeys[j]).replace('][', '.')).replace('[', '.')).replace(']', '')
                    citems = (items).get(ckeys[j])
                    tempdic = {}
                    for item in citems:
                        if 'type' not in item and 'diff' not in item:
                            tempdic[item] = citems[item]
                    if key == "Changes":
                        bool = 1
                        newdic[key][ckey] = tempdic
                    else:
                        dic[ckey] = tempdic
                if bool == 0:
                    if key not in newdic:
                        newdic[key] = dic
                    else:
                        temp = newdic.get(key)
                        temp.append(dic)
                        newdic[key] = temp
        keys = list(newdic.keys())
        for i in range(0, len(keys)):
            item = newdic.get(keys[i])
            if len(item) == 0:
                del newdic[keys[i]]
            else:
                sres += keys[i] + ":\n************************************\n\n"
                if isinstance(item, list):
                    newList = []
                    for j in range(0,len(item)):
                        if isinstance(item[j], list):
                            dic = {}
                            for temp in item[j]:
                                sres += "\t" + temp.replace('\n', ' ') + "\n"
                                value = ''
                                if 'removed' in keys[i]:
                                    value = temp.replace("root", 'filedata1').replace('.', '[', 1).replace('.', '][')
                                    value = eval((value + ']'))
                                elif 'added' in keys[i]:
                                    value = temp.replace("root", 'filedata2').replace('.', '[', 1).replace('.', '][')
                                    value = eval((value + ']'))
                                sres += "\t\tvalue: " + str(value).replace('\n', ' ') + "\n\n"
                                dic[temp] = value
                            newList.append(dic)
                        else:
                            newList.append(item[j])
                            li = list(item[j].keys())
                            for x in range(0, len(li)):
                                sres += "\t" + li[x] + "\n"
                                for temp in item[j].get(li[x]):
                                    sres += "\t\t" + temp + ": " + str(item[j].get(li[x]).get(temp)).replace('\n', ' ')+ "\n\n"
                else:
                    li = list(item.keys())
                    for x in range(0, len(li)):
                        sres += "\t" + li[x] + "\n"
                        #for temp in item.get(li[x]):
                        #    sres += "\t\t" + temp + ": " + str(item.get(li[x]).get(temp)) + "\n"
                        temp = comparatorobj.get_difference_in_two_strings(str(item.get(li[x]).get("old_value")),
                                                                                   str(item.get(li[x]).get("new_value")))
                        sres += "\t\told_value: " + temp[0] + "\n"
                        sres += "\t\tnew_value: " + temp[1] + "\n\n"
                        newdic[keys[i]][li[x]]["old_value"] = temp[0]
                        newdic[keys[i]][li[x]]["new_value"] = temp[1]
        return [sres, newdic]

    def remodeling_config_text_result(self, dic):
        li = list(dic.keys())
        sres = ''
        for x in range(0, len(li)):
            sres += li[x] + "\n\n"
            for temp in dic.get(li[x]):
                sres += "\t" + temp + "\n"
            sres += "\n"
        return sres

    def remodeling_text_config(self, data):
        data = data.replace('\t', '    ')
        dic = {}
        li = data.split('\n')
        res = ''
        bool = 0
        indx = []
        for i in range(0, len(li)):
            line = (li[i].replace(' ', ''))
            if '\r' in li[i]:
                li[i] = li[i].replace('\r', '\\r')
            elif line == 'exit' or line == '':
                continue
            elif '#' in line[0]:
                continue
            elif re.match("echo (.*)", li[i]):
                bool = 1
                if len(dic) > 0:
                    indx = list(dic.keys())
                    indx.sort()
                    for j in range(0, len(indx)):
                        if j == len(indx)-1:
                            res += dic[indx[j]][indx[j]:]
                        else:
                            res += dic[indx[j]][indx[j]:] + '.'
                    res += '\n'
                dic = {}
                dic[0] = re.findall("echo (.*)", li[i])[0]
                continue
            elif bool == 0:
                continue
            indx = list(dic.keys())
            indx.sort()
            temp = (li[i].replace(' ', ''))[0]
            lineindex = li[i].find(temp)
            if max(indx) < lineindex:
                dic[lineindex] = li[i]
            elif max(indx) == lineindex:
                for j in range(0, len(indx)):
                    if j == len(indx)-1:
                        res += dic[indx[j]][indx[j]:]
                    else:
                        res += dic[indx[j]][indx[j]:] + '.'
                res += '\n'
                dic[lineindex] = li[i]
            elif max(indx) > lineindex:
                for j in range(0, len(indx)):
                    if j == len(indx)-1:
                        res += dic[indx[j]][indx[j]:]
                    else:
                        res += dic[indx[j]][indx[j]:] + '.'
                res += '\n'
                dic[lineindex] = li[i]
                tempindex = indx.index(lineindex) + 1
                for j in range(tempindex, len(indx)):
                    del dic[indx[j]]
        if res == '':
            res = '\n'.join(li)
        return res

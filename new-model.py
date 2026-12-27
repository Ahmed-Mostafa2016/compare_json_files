from collections import defaultdict

import json

def change_xpath_to_dote_notation(xpath: str, patterns: list):
    xpath = xpath.replace('][', '.')
    xpath = xpath.replace('[', '')
    xpath = xpath.replace(']', '')
    xpath = xpath.replace("'", "")
    for pattern in patterns:
        xpath = xpath.replace(f"{pattern}.", "")
    return xpath

def convert_dict(condition: dict, pattern: list, filter: bool=False):
    temp = [[],[]]
    count = 0
    for key, xpath in condition.items():
        temp[0].append(key)
        if filter and count == 1:
            temp[1].append(xpath)
        else:
            count += 1
            temp[1].append(change_xpath_to_dote_notation(xpath, pattern))
    return temp

def remodel_conditions_xpath(conditions: list, excluded_conditions: list):
    dic = defaultdict()
    for cond_index, condition in enumerate(conditions):
        if condition['Type'] in excluded_conditions:
            continue
        if 'Iterate' in condition:
            dic["iterator_prior"] = convert_dict(condition['Iterate'][0], condition['Pattern'])
            dic["iterator_post"] = convert_dict(condition['Iterate'][1], condition['Pattern'])
        if 'Compare' in condition:
            dic["compare_prior"] = convert_dict(condition['Compare'][0], condition['Pattern'])
            dic["compare_post"] = convert_dict(condition['Compare'][1], condition['Pattern'])
        if 'Filter' in condition:
            dic["filter_attribute_prior"] = convert_dict(condition['Filter'][0], condition['Pattern'], True)
            dic["filter_attribute_post"] = convert_dict(condition['Filter'][1], condition['Pattern'], True)
        if 'Match' in condition:
            dic["filter_attribute_prior"] = convert_dict(condition['Match'][0], condition['Pattern'], True)
            dic["filter_attribute_post"] = convert_dict(condition['Match'][1], condition['Pattern'], True)
        if 'Operator' in condition:
            dic["Operator"] = condition['Operator']
            
        log = [[],[],[]]
        for key, value in (condition['Reply']['Log']).items():
            for index, pattern in enumerate(condition['Pattern']):
                if condition['Pattern'][index] in value:
                    log[2].append(condition['Pattern'][index])
            if '$' in value:
                log[0].append(key)
                log[1].append(change_xpath_to_dote_notation(value, condition['Pattern']))
                
                
                
        dic['log'] = log
        conditions[cond_index] = dic
    return conditions
    

with open(r"new-template.json", "r") as file2:
    data = json.load(file2)
    dic = remodel_conditions_xpath(data['CheckTemplate1']['Conditions'], ['Compare', 'fully compare', 'flapping check'])
    print()
    
# l2vpn esi validation
def check_esi_duplication(root, node, esi_id):
    current_node_id = node
    current_esi = esi_id

    # Check all other instances for the same ESI
    xpath_expr = (
        f"/l2vpn-ntw:l2vpn-ntw/vpn-services/vpn-service/vpn-nodes/"
        f"vpn-node[vpn-node-id != '{current_node_id}']/signaling-option/evpn/bgp-evpn/ethernet-segment[esi = '{current_esi}']"
    )

    matches = root.xpath.eval(xpath_expr)
    if matches:
        return True
    return False
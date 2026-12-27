import json
from collections import defaultdict
import re

import polars as pl
import pandas as pd


def flatten_json_unique(data, sep="."):
    """
    Traverse JSON recursively and return a flat dictionary.

    If the same leaf key appears multiple times, the function uses
    upper-level path parts to make the key unique.

    Example:
        device.name      -> device_name
        interface.name   -> interface_name
    """

    items = []

    def traverse(obj, path):
        if isinstance(obj, dict):
            if not obj:
                items.append((path, obj))
            else:
                for key, value in obj.items():
                    traverse(value, path + [str(key)])

        elif isinstance(obj, list):
            if not obj:
                items.append((path, obj))
            else:
                for index, value in enumerate(obj):
                    traverse(value, path + [str(index)])

        else:
            items.append((path, obj))

    traverse(data, [])

    # Start with the last key only
    suffix_length = [1] * len(items)

    def build_key(path, length):
        return sep.join(path[-length:])

    while True:
        keys = [build_key(path, suffix_length[i]) for i, (path, value) in enumerate(items)]

        duplicates = defaultdict(list)
        for i, key in enumerate(keys):
            duplicates[key].append(i)

        duplicated_indexes = []
        for key, indexes in duplicates.items():
            if len(indexes) > 1:
                duplicated_indexes.extend(indexes)

        if not duplicated_indexes:
            break

        changed = False
        for i in duplicated_indexes:
            path = items[i][0]
            if suffix_length[i] < len(path):
                suffix_length[i] += 1
                changed = True

        # If still duplicated and no more upper levels exist, add numeric suffix
        if not changed:
            result = {}
            counter = defaultdict(int)

            for i, (path, value) in enumerate(items):
                key = build_key(path, suffix_length[i])
                counter[key] += 1

                if counter[key] > 1:
                    key = key + sep + str(counter[key])

                result[key] = value

            return result

    result = {}
    for i, (path, value) in enumerate(items):
        if value == '2a01:8ff:2f10:4341::1':
            print()
        print(i)
        print(path)
        print(value)
        print(suffix_length[i])
        key = build_key(path, suffix_length[i])
        result[key] = value

    return result

def create_dictionary_levels(dic):
    levels = []
    for key, value in dic.items():
        if key == "1.lsr-id":
            print()
        count = 0
        findings = re.findall(r"\d+\.", key)
        count = len(findings)
        try:
            # key = key.replace(findings[-1],'')
            if count == 1:
                temp = levels[count]
                try:
                    temp = temp[int(findings[0].replace('.', ''))]
                except IndexError as e:
                    temp.append({key:value})
                    continue
                temp[key] = value
            else:
                temp = levels[count]
                for i in range(0, len(findings)-1):
                    try:
                        temp = temp[int(findings[i].replace('.', ''))]
                        temp[key] = value
                    except IndexError as e:
                        temp.append({key:value})
                        continue
                
            # levels[count][int(findings[count-1].replace('.', ''))][key] = value
            print(levels)
        except IndexError as e:
            levels.append([{key:value}])
    return levels
        
def flatten_json_full_path(data, sep="."):
    result = {}

    def traverse(obj, path):
        if isinstance(obj, dict):
            for key, value in obj.items():
                traverse(value, path + [str(key)])

        elif isinstance(obj, list):
            for index, value in enumerate(obj):
                traverse(value, path + [str(index)])

        else:
            result[sep.join(path)] = obj

    traverse(data, [])
    return result
 
# def normalize_key(key):
#     """
#     Convert key names to dataframe-friendly column names.
#     Example:
#         protocol-information.ta-state -> protocol_information_ta_state
#     """
#     return key.replace("-", "_").replace(".", "_")


def rearrange_flat_json_for_polars(flat_data, id_column="peer_index"):
    """
    Convert flat JSON dictionary into list of dictionaries.

    Rules:
    1. Keys starting with number are treated as records:
       0.lsr-id -> row 0
       1.lsr-id -> row 1

    2. Keys without starting number are treated as global values:
       node-name -> copied to all rows

    3. Repeated nested sections are converted to list columns:
       0.ldp-nbr-bound-ipv4-address-info.0.address.ipv4
       0.ldp-nbr-bound-ipv4-address-info.1.address.ipv4

       becomes:
       ldp_nbr_bound_ipv4_address_info_address_ipv4 = [
           "10.6.199.233",
           "10.10.132.132"
       ]
    """

    rows = defaultdict(dict)
    global_values = {}

    # Temporary storage for repeated indexed values
    repeated_values = defaultdict(dict)

    for full_key, value in flat_data.items():
        if value == '188.111.184.2':
            print()
        parts = full_key.split(".")

        # Case 1: global key, example: node-name
        if not parts[0].isdigit():
            global_values[full_key] = value
            continue

        # Main record index, example: 0, 1, 2
        record_id = int(parts[0])
        rows[record_id][id_column] = record_id

        remaining_parts = parts[1:]

        if not remaining_parts:
            continue

        # Find nested numeric indexes after the main record id
        # Example:
        # 0.ldp-nbr-bound-ipv4-address-info.3.address.ipv4
        # remaining_parts = [
        #   "ldp-nbr-bound-ipv4-address-info", "3", "address", "ipv4"
        # ]
        nested_index_positions = [
            i for i, part in enumerate(remaining_parts)
            if part.isdigit()
        ]

        # Case 2: normal scalar value
        # Example:
        # 0.lsr-id
        # 0.protocol-information.ta-state
        if not nested_index_positions:
            column_name = ".".join(remaining_parts)
            rows[record_id][column_name] = value
            continue

        # Case 3: repeated nested values
        # Use the first nested numeric index as the list index
        nested_pos = nested_index_positions[0]
        list_index = int(remaining_parts[nested_pos])

        before_index = remaining_parts[:nested_pos]
        after_index = remaining_parts[nested_pos + 1:]

        # Example column:
        # ldp_nbr_bound_ipv4_address_info_address_ipv4
        column_parts = before_index + after_index
        column_name = ".".join(column_parts)

        repeated_values[(record_id, column_name)][list_index] = value

    # Convert repeated values to ordered lists
    for (record_id, column_name), indexed_values in repeated_values.items():
        ordered_list = [
            indexed_values[index]
            for index in sorted(indexed_values.keys())
        ]
        rows[record_id][column_name] = ordered_list

    # Copy global values to all rows
    final_rows = []
    x = sorted(rows.keys())
    for record_id in sorted(rows.keys()):
        row = {}

        # Add global values first
        row.update(global_values)

        # Add record-specific values
        row.update(rows[record_id])

        final_rows.append(row)

    return final_rows


def flat_paths_to_records(
    flat_dict,
    anchor_name,
    sep=".",
    output_sep="/",
    remove_list_indexes=True,
    include_anchor_index=True
):
    """
    Convert a flat dictionary with full JSON paths into a list of dictionaries.

    Example input key:
        .0.xxx.nodes.node.0.default-vrf.neighbors.neighbor.1.lsr-id

    anchor_name:
        The repeated object that should become one row.
        Example: "neighbor"

    Result:
        [
            {
                "/xxx/nodes/node/node-name": "0/RP0/CPU0",
                "/xxx/nodes/node/default-vrf/neighbors/neighbor/lsr-id": "188.111.184.21",
                ...
            }
        ]

    If duplicated normalized keys exist inside the same row, values are stored as list.
    """

    def is_index(token):
        return token.isdigit()

    def split_path(path):
        # remove leading/trailing separators and empty tokens
        return [p for p in path.strip(sep).split(sep) if p != ""]

    def normalize_tokens(tokens):
        if remove_list_indexes:
            tokens = [t for t in tokens if not is_index(t)]
        return output_sep + output_sep.join(tokens)

    def add_value(record, key, value):
        """
        If key already exists, convert it to list and append.
        This is important for repeated child lists like:
        ldp-nbr-bound-ipv4-address-info.0.address.ipv4
        ldp-nbr-bound-ipv4-address-info.1.address.ipv4
        """
        if key not in record:
            record[key] = value
        else:
            if not isinstance(record[key], list):
                record[key] = [record[key]]
            record[key].append(value)

    records_by_anchor = {}
    parent_values = {}

    for full_path, value in flat_dict.items():
        tokens = split_path(full_path)

        # Find anchor_name followed by numeric index
        anchor_pos = None
        anchor_index = None

        for i in range(len(tokens) - 1):
            if tokens[i] == anchor_name and is_index(tokens[i + 1]):
                anchor_pos = i
                anchor_index = tokens[i + 1]
                break

        # Path does not belong to the repeated anchor, so it is parent/common data
        if anchor_pos is None:
            key = normalize_tokens(tokens)
            add_value(parent_values, key, value)
            continue

        # Create one row per anchor index
        if anchor_index not in records_by_anchor:
            records_by_anchor[anchor_index] = {}

            if include_anchor_index:
                records_by_anchor[anchor_index][f"/{anchor_name}_index"] = int(anchor_index)

        # Remove the anchor index from the column path
        # neighbor.0.lsr-id -> neighbor.lsr-id
        normalized_tokens = tokens[:anchor_pos + 1] + tokens[anchor_pos + 2:]

        key = normalize_tokens(normalized_tokens)

        add_value(records_by_anchor[anchor_index], key, value)

    # Add parent/common values to every record
    final_records = []

    for anchor_index in sorted(records_by_anchor, key=lambda x: int(x)):
        row = {}

        # parent values first
        for k, v in parent_values.items():
            row[k] = v

        # anchor-specific values
        for k, v in records_by_anchor[anchor_index].items():
            row[k] = v

        final_records.append(row)

    return final_records


def rename_duplicated_column_name(keys: list, col_name: str) -> str:
    """This method will rename any duplicated name with sequence in the dataframe and use in the coversion class.

    Args:
        keys: 
            List of new dictionary keys for the current row.
        col:
            List of old dataframe.
        index:
            The sequence number for this column.
    Returns:
        will return the name of the column.
    """
    
    regex = r'^' + col_name
    c = 0
    for indx, key in enumerate(keys):
        if re.match(regex, key):
            c += 1
    return col_name + str(c)


from collections import OrderedDict


def split_path(path):
    """
    Split full path into parts.

    Example:
    'network.nodes.node.0.name'
    becomes:
    ['network', 'nodes', 'node', '0', 'name']
    """
    return path.split(".")


def is_index(value):
    """
    Check if path part is a list index.
    """
    return value.isdigit()


def extract_anchor_key(path, anchor_name):
    """
    Extract unique anchor path from a full path.

    Example:
    path:
      network.nodes.node.0.default-vrf.neighbors.neighbor.1.remote-as

    anchor_name:
      neighbor

    returns:
      network.nodes.node.0.default-vrf.neighbors.neighbor.1

    If anchor is not found, return None.
    """
    parts = split_path(path)

    for i, part in enumerate(parts):
        if part == anchor_name:
            # anchor must be followed by index
            if i + 1 < len(parts) and is_index(parts[i + 1]):
                return ".".join(parts[:i + 2])

    return None


def get_parent_anchor_key(path, anchor_key):
    """
    Return True if path belongs under this anchor_key.
    """
    return path.startswith(anchor_key + ".") or path == anchor_key


def extract_indexed_chain(path):
    """
    Extract all indexed containers from path.

    Example:
    network.nodes.node.0.default-vrf.neighbors.neighbor.1.remote-as

    returns:
    [
        ('node', '0'),
        ('neighbor', '1')
    ]
    """
    parts = split_path(path)
    result = []

    for i in range(len(parts) - 1):
        if is_index(parts[i + 1]):
            result.append((parts[i], parts[i + 1]))

    return result


def same_parent_chain(path, anchor_key):
    """
    Check if a parent attribute should be inherited by the anchor row.

    Example:
    Parent:
      network.nodes.node.0.name

    Anchor:
      network.nodes.node.0.default-vrf.neighbors.neighbor.1

    This should return True because node.0 is parent of neighbor.1.
    """
    path_parts = split_path(path)
    anchor_parts = split_path(anchor_key)
    count = 0
    for p_part, an_part in zip(path_parts, anchor_parts):
        if p_part == an_part:
            count += 1
        else:
            break
    
    if (len(path_parts)-count) == (len(anchor_parts)-count):
        return True

    # Parent path must be shorter than anchor path
    if len(path_parts) >= len(anchor_parts):
        return False

    # Parent attribute should share same prefix with anchor
    return anchor_key.startswith(".".join(path_parts[:-1]))


def convert_paths_to_rows(flat_data, anchor_names):
    """
    Convert flat full-path dictionary to list of row dictionaries.

    Parameters:
    flat_data:
        Dictionary where keys are full JSON paths.

    anchor_names:
        List of anchor container names.
        Example:
            ['neighbor']
            ['interface']
            ['node', 'neighbor']

    Returns:
        rows as list of OrderedDict.
    """

    if isinstance(anchor_names, str):
        anchor_names = [anchor_names]

    rows = OrderedDict()

    # Step 1: Create rows based on anchor occurrences
    for path, value in flat_data.items():
        for anchor_name in anchor_names:
            anchor_key = extract_anchor_key(path, anchor_name)

            if anchor_key:
                if anchor_key not in rows:
                    rows[anchor_key] = OrderedDict()
                    rows[anchor_key]["_row_path"] = anchor_key
                    rows[anchor_key]["_anchor_name"] = anchor_name

                rows[anchor_key][path] = value

    # Step 2: Add parent attributes to each row
    for anchor_key, row in rows.items():
        removed_index_from_anchor = len(anchor_key.split('.')[-1]) * -1
        for path, value in flat_data.items():
            # Skip if already added
            # F F  
            if path in row or anchor_key[:removed_index_from_anchor] in path:
                continue

            # Add parent attributes only
            if same_parent_chain(path, anchor_key):
                row[path] = value

    return list(rows.values())


from collections import defaultdict, OrderedDict
import re


def is_index(token):
    return str(token).isdigit()


def extract_indexed_containers(path):
    """
    Extract indexed containers from a full path.

    Example:
    devices.device.0.neighbors.neighbor.1.remote-as

    Returns:
    [
        ("device", 0),
        ("neighbor", 1)
    ]
    """
    parts = path.split(".")
    containers = []

    for i in range(1, len(parts)):
        if is_index(parts[i]):
            if i == 1:
                container_name = '__ROOT__'
            else:
                container_name = parts[i - 1]
            container_index = int(parts[i])
            containers.append((container_name, container_index))

    return containers


def get_leaf_after_anchor(path, anchor_name):
    """
    Get the attribute part after anchor index.

    Example:
    path:
      devices.device.0.neighbors.neighbor.1.remote-as

    anchor:
      neighbor

    returns:
      remote-as
    """
    parts = path.split(".")

    for i in range(len(parts) - 1):
        if parts[i] == anchor_name and is_index(parts[i + 1]):
            return ".".join(parts[i + 2:])

    return None


def analyze_possible_anchors(flat_dict):
    """
    Analyze all possible indexed containers and calculate statistics.
    """
    stats = defaultdict(lambda: {
        "row_keys": set(),
        "attributes": set(),
        "paths_count": 0,
        "depth_sum": 0,
    })

    for path in flat_dict:
        chain = extract_indexed_containers(path)

        for depth, (container_name, container_index) in enumerate(chain, start=1):
            row_key = tuple(chain[:depth])
            leaf = get_leaf_after_anchor(path, container_name)

            stats[container_name]["row_keys"].add(row_key)
            stats[container_name]["paths_count"] += 1
            stats[container_name]["depth_sum"] += depth

            if leaf:
                stats[container_name]["attributes"].add(leaf)

    result = {}

    for anchor, data in stats.items():
        row_count = len(data["row_keys"])
        attribute_count = len(data["attributes"])
        paths_count = data["paths_count"]
        avg_depth = data["depth_sum"] / paths_count if paths_count else 0

        result[anchor] = {
            "row_count": row_count,
            "attribute_count": attribute_count,
            "paths_count": paths_count,
            "avg_depth": avg_depth,
            "attributes": sorted(data["attributes"]),
        }

    return result


def choose_best_anchor(flat_dict, min_rows=1, min_attributes=1):
    """
    Dynamically choose the best anchor based on scoring.
    """
    stats = analyze_possible_anchors(flat_dict)

    scored = []

    for anchor, data in stats.items():
        row_count = data["row_count"]
        attribute_count = data["attribute_count"]
        paths_count = data["paths_count"]
        avg_depth = data["avg_depth"]

        if row_count < min_rows:
            continue

        if attribute_count < min_attributes:
            continue

        score = (
            row_count * 3 +
            attribute_count * 5 +
            avg_depth * 2
        )

        scored.append({
            "anchor": anchor,
            "score": score,
            "row_count": row_count,
            "attribute_count": attribute_count,
            "paths_count": paths_count,
            "avg_depth": avg_depth,
            "attributes": data["attributes"],
        })

    scored.sort(key=lambda x: x["score"], reverse=True)

    if not scored:
        return None, stats

    return scored[0], stats

def insert_with_prefix(od, key):
    # Check if the key already exists
    if key in od:
        counter = 1
        # Increment the index until a unique key is found
        while f"{key}{counter}" in od:
            counter += 1
        key = f"{key}{counter}"
    
    return key

def remove_anchor_from_keys(dic, anchor_path, end_bool=False):
    for key in list(dic.keys()):
        if anchor_path in key:
            new_key= key.replace(anchor_path,'',1)
            if new_key in dic:
                if end_bool:
                    dic[insert_with_prefix(dic, new_key)[1:]] = dic.pop(key)
                else:
                    dic[insert_with_prefix(dic, new_key)] = dic.pop(key)
                continue
            if end_bool:
                dic[key.replace(anchor_path,'',1)[1:]] = dic.pop(key)
            else:
                dic[key.replace(anchor_path,'',1)] = dic.pop(key)
        else:
            if end_bool:
                dic[key[1:]] = dic.pop(key)
    return dic

def convert_listoflist(result):
    temp = defaultdict(str)
    bool = True
    for key ,value in result.items():
        if not(re.match(r'\d+.*', key)):
            bool = False
            break
        temp[f"iterator.{key}"] = value
    return bool, temp

"""
mpls-ldp nodes node default-vrf neighbors neighbor json.json
show bgp neighbor {Neighbor} advertised-count.json
C:\\Users\\MostafaA11\\Downloads\\com-tes\\ctl\\2026-08-14_112\\PRE\\show bgp neighbor {Neighbor} advertised-count.json
admin show environment power _ noprompts.json
show bgp all all summary.json
interfaces interface-xr interface json.json
sh nv satellite status satellite 100.json
C:\\Users\\MostafaA11\\Downloads\\nokia_all\\10.10.128.3_FFMPOS1\\2026-08-22_110\\PRE\\show router {serviceId} interface.json
show router ldp session.json
"""

def convert_json_to_pandas_dataframe_without_concat(data, iteration_num):
    try:
        df = None
        if not (isinstance(data, list)):
            df = pd.json_normalize(data)
        else:
            # print(data[0])
            # df = pd.json_normalize(data[0])
            rows = []
            def extract(obj):
                if isinstance(obj, dict):
                    rows.append(obj)
                elif isinstance(obj, list):
                    for x in obj:
                        extract(x)
            extract(data)
            df = pd.json_normalize(rows)
        for iterate in range(0, iteration_num - 1):
            bool = 0
            finBool = 1
            cols = df.columns
            # NEW: collect rows here instead of concat
            rows_list = []
            for i in range(0, len(df[cols[0]])):  # rows
                bool = 0
                dic = {}
                for j in range(0, len(cols)):  # columns
                    if bool == 0 and (
                        (type(df[cols[j]][i]) is dict)
                        or (isinstance(df[cols[j]][i], list))
                    ):
                        temp = pd.json_normalize(df[cols[j]][i])
                        col = temp.columns
                        if len(col) == 0:
                            li = [df[cols[j]][i]]
                            dic[cols[j]] = li
                            continue
                        length = len(temp[col[0]])
                        keys = list(dic.keys())
                        for d in range(0, len(keys)):
                            if length > len(dic[keys[d]]):
                                dic[keys[d]] = dic[keys[d]] * length
                        keys = list(dic.keys())
                        for d in range(0, len(col)):
                            if col[d] not in dic:
                                dic[col[d]] = list(temp[col[d]])
                            else:
                                c = 0
                                keys = list(dic.keys())
                                regex = r'^' + col[d]
                                for r in range(0, len(keys)):
                                    if re.match(regex, keys[r]):
                                        c = c + 1
                                dic[(col[d] + str(c))] = list(temp[col[d]])
                        bool = 1
                    elif bool == 0:
                        li = [df[cols[j]][i]]
                        dic[cols[j]] = li
                    elif bool == 1:
                        keys = list(dic.keys())
                        li = [df[cols[j]][i]]
                        if cols[j] not in dic:
                            dic[cols[j]] = li * len(dic[keys[0]])
                        else:
                            c = 0
                            regex = r'^' + cols[j]
                            for r in range(0, len(keys)):
                                if re.match(regex, keys[r]):
                                    c = c + 1
                            dic[(cols[j] + str(c))] = (
                                li * len(dic[keys[0]])
                            )
                if bool == 0 and i == 0:
                    finBool = 0
                    break
                # NEW: replace DataFrame creation + concat
                temp_df = pd.DataFrame(dic)
                rows_list.extend(temp_df.to_dict("records"))
            if bool == 0 and finBool == 0:
                break
            elif bool == 1 or finBool == 1:
                # NEW: create dataframe once
                df = pd.DataFrame.from_records(rows_list)
        df[list(df.columns)] = df[list(df.columns)].astype(str)
        return df
    except Exception as e:
        print(e)
        return pd.DataFrame()
        

with open(r"C:\\Users\\MostafaA11\\Downloads\\nokia_all\\10.10.128.3_FFMPOS1\\2026-08-22_110\\PRE\\show router ldp session.json", "r") as file2:
    data = json.load(file2)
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

    # df = convert_json_to_pandas_dataframe_without_concat(data, 9)
    # df.to_excel(f"test-pd.xlsx")

    result = flatten_json_full_path(data)
    print(type(result))
    # result = flatten_json_unique(data)
    
    with open('res.txt', 'w') as f:
        f.write(str(result))
 
    anchor = choose_best_anchor(result)
    
    bool, temp = convert_listoflist(result)
    if bool:
        rows = convert_paths_to_rows(temp, ['iterator'])

    if anchor[0] is not None and not(bool):
        rows = convert_paths_to_rows(result, [anchor[0]['anchor']])


    while True:
        dic_small_norm_data = []
        for index, row in enumerate(rows):
            dic = row.copy()
            anchor_path = ''
            if "_row_path" in dic and "_anchor_name" in dic:
                anchor_path = dic["_row_path"]
                del dic["_row_path"]
                del dic["_anchor_name"]
            dic = remove_anchor_from_keys(dic, anchor_path)
            
            anchor = choose_best_anchor(dic)
            bool, temp = convert_listoflist(dic)
            if bool:
                dic = temp
                rows = convert_paths_to_rows(dic, ['iterator'])
            # print(anchor)
            if anchor[0] is None:
                dic_small_norm_data.append(dic)
                # print(break_count)
                continue
            if anchor[0]['anchor'] == '':
                dic_small_norm_data.append(dic)
                # print(break_count)
                continue
            # print('out break')
            print(anchor[0]['anchor'])
            break_count = 0
            rows_new_level = convert_paths_to_rows(dic, [anchor[0]['anchor']])
            
            exclude = []
            for key in dic.keys():
                if anchor[0]['anchor'] in key:
                    exclude.append(key)
            
            dic_exclude = {key: val for key, val in dic.items() if key not in exclude}
            
            for row_l in rows_new_level:
                row_l.update(dic_exclude)
            dic_small_norm_data += rows_new_level
        print(f"rows: {len(rows)}")
        if  len(rows) == len(dic_small_norm_data) and anchor[0] is None:
            for index, dic in enumerate(dic_small_norm_data):
                anchor_path = ''
                if "_row_path" in dic and "_anchor_name" in dic:
                    anchor_path = dic["_row_path"]
                    del dic["_row_path"]
                    del dic["_anchor_name"]
                dic_small_norm_data[index] = remove_anchor_from_keys(dic, anchor_path, True)
            rows = dic_small_norm_data
            break
        rows = dic_small_norm_data
    with open('res.txt', 'w') as f:
        f.write(str(result))
    df = pl.DataFrame(rows)
    df.write_excel(f"test.xlsx")



# with open(r"C:\Users\MostafaA11\Downloads\com-tes\ASR9k_bulk_all.json", "r") as file1:
#     bulk = json.load(file1)
#     for f in bulk["CheckQueue"]["Package"]:
#         with open(f"{bulk["CheckQueue"]["PrintoutFolderPath1"]}{f["Printout1"]}", "r") as file2:
#             print(f"{bulk["CheckQueue"]["PrintoutFolderPath1"]}{f["Printout1"]}")
#             data = json.load(file2)
#             if  f["Printout1"] == "admin show environment power _ noprompts.json": 
#                 print()
#             if not(data):
#                 print('empty file')
#                 continue

#             result = flatten_json_full_path(data)
#             print(type(result))
#             # result = flatten_json_unique(data)

#             anchor = choose_best_anchor(result)

#             if anchor[0] is None:
#                 rows = convert_paths_to_rows(result, [])
#             else:
#                 rows = convert_paths_to_rows(result, [anchor[0]['anchor']])


#             while True:
#                 dic_small_norm_data = []
#                 for index, row in enumerate(rows):
#                     dic = row.copy()
#                     anchor_path = ''
#                     if "_row_path" in dic and "_anchor_name" in dic:
#                         anchor_path = dic["_row_path"]
#                         del dic["_row_path"]
#                         del dic["_anchor_name"]
#                     for key in list(dic.keys()):
#                         if anchor_path in key:
#                             new_key= key.replace(anchor_path,'',1)
#                             if new_key in dic:
#                                 dic[insert_with_prefix(dic, new_key)] = dic.pop(key)
#                                 continue
#                             dic[key.replace(anchor_path,'',1)] = dic.pop(key)
                    
#                     anchor = choose_best_anchor(dic)
#                     # print(anchor)
#                     if anchor[0] is None:
#                         dic_small_norm_data.append(dic)
#                         # print(break_count)
#                         continue
#                     if anchor[0]['anchor'] == '':
#                         dic_small_norm_data.append(dic)
#                         # print(break_count)
#                         continue
#                     # print('out break')
#                     print(anchor[0]['anchor'])
#                     break_count = 0
#                     rows_new_level = convert_paths_to_rows(dic, [anchor[0]['anchor']])
                    
#                     exclude = []
#                     for key in dic.keys():
#                         if anchor[0]['anchor'] in key:
#                             exclude.append(key)
                    
#                     dic_exclude = {key: val for key, val in dic.items() if key not in exclude}
                    
#                     for row_l in rows_new_level:
#                         row_l.update(dic_exclude)
#                     dic_small_norm_data += rows_new_level
#                 print(f"rows: {len(rows)}")
#                 if  len(rows) == len(dic_small_norm_data):
#                     rows = dic_small_norm_data
#                     break
#                 rows = dic_small_norm_data
#             df = pl.DataFrame(rows)
#             df.write_excel(f"{bulk["CheckQueue"]["OutputPath"]}{f["Printout1"]}.xlsx")
# with open('res.txt', 'w') as f:
#     f.write(str(rows))
        
# print(result)

# rows = defaultdict(list)

# for k,v in result.items():
#     all_indx = re.findall(r'\d+\.', k)
#     level = len(all_indx)
#     p = ''.join(all_indx)
#     i = (all_indx[-1]).replace('.', '')
#     rows[level] = rows[level] + [(k,v,p,i)]
    
# with open('res.txt', 'w') as f:
#     f.write(str(rows))
    
# for v, li in rows.items():
#     li2 = []
#     li_container = []
#     for item in li:
#         positions = re.findall(r'\d+\.', item[0])
#         print(positions)
#         last_pos = positions[-1]
#         parent_index = positions[-2].replace('.','')
#         index = int(last_pos.replace('.',''))
#         key_name = (item[0].split(last_pos)[-1])
#         if parent_index == '1':
#             print()
#         try:
#             if key_name in li2[index] and li2[index]['parent_index'] == parent_index:
#                 key_name = rename_duplicated_column_name(list(li2[index].keys()), key_name)
#                 li2[index][key_name] = str(item[1])
#             elif key_name not in li2[index]:
#                 li2[index][key_name] = str(item[1])
#             elif li2[index]['parent_index'] != parent_index:
#                 li_container.append(li2)
#                 li2 = []
#                 raise IndexError
#         except IndexError as e:
#             dic = defaultdict(str)
#             dic['parent_index'] = parent_index
#             dic[(item[0].split(last_pos)[-1])] = str(item[1])
#             li2.append(dic)
#     rows[v] = li_container +li2
        
    

# result = flat_paths_to_records(
#     flat_dict=result,
#     anchor_name="neighbor"
# )

# df = pd.DataFrame(records)

# result = create_dictionary_levels(result)





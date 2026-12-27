import pandas as pd
from collections import defaultdict, OrderedDict
import re

class conversion:

    def convert_json_to_pandas_dataframe_with_concat(self, data, iteration_num):
        #print("process run "+ str(os.getpid()))
        #print("parent process"+ str(os.getppid()))
        try:
            df = None
            if isinstance(data, list):
                df = pd.json_normalize(data[0])
            else:
                df = pd.json_normalize(data)
            #print(df)
            for iterate in range(0, iteration_num-1):
                bool = 0
                finBool = 1
                old = pd.DataFrame()
                cols = df.columns
                dic = {}
                for i in range(0,len(df[cols[0]])): #rows
                    bool = 0
            #        print('dic')
            #        print(dic)
                    dic = {}
                    repitecol = {}
                    for j in range(0,len(cols)):    #columns
            #            print('column name')
            #            print(df[cols[j]][i])
            #            print(type(df[cols[j]][i]) is dict)
            #            print(isinstance(df[cols[j]][i], list))
                        if bool == 0 and ((type(df[cols[j]][i]) is dict) or (isinstance(df[cols[j]][i], list))):
                            temp = pd.json_normalize(df[cols[j]][i])
            #                print('temp')
            #                print(temp)
                            col = temp.columns
                            if len(col) == 0:
                                li = [df[cols[j]][i]]
                                dic[cols[j]] = li
                                continue
            #                print('col')
            #                print(col)
                            length = len(temp[col[0]])
                            keys = list(dic.keys())
            #                print('keys')
            #                print(keys)
            #                print('dic in ...')
            #                print(dic)
                            for d in range(0,len(keys)):
                                if length > len(dic[keys[d]]):
                                    dic[keys[d]] = dic[keys[d]] * length

                            keys = list(dic.keys())
                            for d in range(0,len(col)):
                                if col[d] not in dic:
                                    dic[col[d]] = list(temp[col[d]])
                                else:
                                    c = 0
                                    keys = list(dic.keys())
            #                        print(col[d])
            #                        print(keys)
                                    regex = r'^' + col[d]
                                    for r in range(0,len(keys)):
                                        if re.match(regex, keys[r]):
                                            c = c + 1
                                    dic[(col[d] + str(c))] = list(temp[col[d]])
                            bool = 1
                        elif bool == 0:
                            li = [df[cols[j]][i]]
                            dic[cols[j]] = li
                        elif bool == 1:
                            keys = list(dic.keys())
            #                print('len')
            #                print(df[cols[j]])
                            li = [df[cols[j]][i]]
            #                print(li)
                            if cols[j] not in dic:
                                dic[cols[j]] = li * len(dic[keys[0]])
                            else:
                                c = 0
                                regex = r'^' + cols[j]
                                for r in range(0, len(keys)):
                                    if re.match(regex, keys[r]):
                                        c = c + 1
                                dic[(col[d] + str(c))] = li * len(dic[keys[0]])
            #                print('normal')
            #                print(dic)
                        #c = input()
                    if bool == 0 and i == 0:
                        finBool = 0
                        break
                    if i == 0:
            #            print(dic)
                        new = pd.DataFrame(dic)
                        old = new
                    else:
            #            print(dic)
                        new = pd.DataFrame(dic)
                        old = pd.concat([old, new]).reset_index(drop=True)
                        #old = old.append(new, ignore_index=True)
            #        print('old')
            #        print(old)
                    #r = input()
                if bool == 0 and finBool == 0:
                    #df.to_excel('prior.xlsx')
                    break
                elif bool == 1 or finBool == 1:
                    df = old
                    #df.to_excel('prior.xlsx')
            df[list(df.columns)] = df[list(df.columns)].astype(str)
            return df
        except:
            return pd.DataFrame()
        #print("process finished " + str(os.getpid()))

    def convert_json_to_pandas_dataframe_without_concat(self, data, iteration_num):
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
        
        
    def flatten_json_full_path(self, data, sep="."):
        result = {}

        def traverse(obj, path):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    traverse(value, path + [str(key)])

            elif isinstance(obj, list):
                for index, value in enumerate(obj):
                    traverse(value, path + [str(index)])

            else:
                result[sep + sep.join(path)] = obj

        traverse(data, [])
        return result
    
    
    def _split_path(self, path):
        """
        Split full path into parts.

        Example:
        'network.nodes.node.0.name'
        becomes:
        ['network', 'nodes', 'node', '0', 'name']
        """
        return path.split(".")


    def _is_index(self, value):
        """
        Check if path part is a list index.
        """
        return value.isdigit()


    def _extract_anchor_key(self, path, anchor_name):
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
        parts = self._split_path(path)

        for i, part in enumerate(parts):
            if part == anchor_name:
                # anchor must be followed by index
                if i + 1 < len(parts) and self._is_index(parts[i + 1]):
                    return ".".join(parts[:i + 2])

        return None


    def _get_parent_anchor_key(self, path, anchor_key):
        """
        Return True if path belongs under this anchor_key.
        """
        return path.startswith(anchor_key + ".") or path == anchor_key

    # same as _extract_indexed_containers
    def _extract_indexed_chain(self, path):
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
        parts = self._split_path(path)
        result = []

        for i in range(len(parts) - 1):
            if self._is_index(parts[i + 1]):
                result.append((parts[i], parts[i + 1]))

        return result

    @DeprecationWarning
    def _same_parent_chain(self, path, anchor_key):
        """
        Check if a parent attribute should be inherited by the anchor row.

        Example:
        Parent:
        network.nodes.node.0.name

        Anchor:
        network.nodes.node.0.default-vrf.neighbors.neighbor.1

        This should return True because node.0 is parent of neighbor.1.
        """
        path_parts = self._split_path(path)
        anchor_parts = self._split_path(anchor_key)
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


    def convert_paths_to_rows(self, flat_data, anchor_names):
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
                anchor_key = self._extract_anchor_key(path, anchor_name)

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
                if path in row or anchor_key[:removed_index_from_anchor] in path:
                    continue

                # Add parent attributes only
                # if _same_parent_chain(path, anchor_key):
                row[path] = value

        return list(rows.values())


    def _extract_indexed_containers(self, path):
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
            if self._is_index(parts[i]):
                container_name = parts[i - 1]
                container_index = int(parts[i])
                containers.append((container_name, container_index))

        return containers


    def _get_leaf_after_anchor(self, path, anchor_name):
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
            if parts[i] == anchor_name and self._is_index(parts[i + 1]):
                return ".".join(parts[i + 2:])

        return None


    def _analyze_possible_anchors(self, flat_dict):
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
            chain = self._extract_indexed_chain(path)

            for depth, (container_name, container_index) in enumerate(chain, start=1):
                row_key = tuple(chain[:depth])
                leaf = self._get_leaf_after_anchor(path, container_name)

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


    def choose_best_anchor(self, flat_dict, min_rows=1, min_attributes=1):
        """
        Dynamically choose the best anchor based on scoring.
        """
        stats = self._analyze_possible_anchors(flat_dict)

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

    def insert_with_prefix(self, od, key):
        # Check if the key already exists
        if key in od:
            counter = 1
            # Increment the index until a unique key is found
            while f"{key}{counter}" in od:
                counter += 1
            key = f"{key}{counter}"
        
        return key

    def remove_anchor_from_keys(self, dic, anchor_path, end_bool=False):
        for key in list(dic.keys()):
            if anchor_path in key:
                new_key= key.replace(anchor_path,'',1)
                if new_key in dic:
                    if end_bool:
                        dic[self.insert_with_prefix(dic, new_key)[1:]] = dic.pop(key)
                    else:
                        dic[self.insert_with_prefix(dic, new_key)] = dic.pop(key)
                    continue
                if end_bool:
                    dic[key.replace(anchor_path,'',1)[1:]] = dic.pop(key)
                else:
                    dic[key.replace(anchor_path,'',1)] = dic.pop(key)
            else:
                if end_bool:
                    dic[key[1:]] = dic.pop(key)
        return dic
    
    def convert_listoflist(self, result):
        temp = defaultdict(str)
        bool = True
        for key ,value in result.items():
            if not(re.match(r'\d+.*', key)):
                bool = False
                break
            temp[f"iterator.{key}"] = value
        return bool, temp
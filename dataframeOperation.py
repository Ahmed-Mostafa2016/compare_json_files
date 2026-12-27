
class dataframeOperation:

    def reorder(self, df, new_position, col_name):
        neworder = df.columns
        neworder.remove(col_name)
        neworder.insert(new_position, col_name)
        return df.select(neworder)

    def add_column_to_df(self, pl, df, vals, names):
        for i in range(0, len(names)):
            df = df.with_columns(pl.Series(name=names[i], values=vals[i]))
        return df

    def delete_columns_from_df(self, df, names):
        cols = df.columns
        for i in range(0, len(cols)):
            try:
                index = names.index(cols[i])
            except:
                df = df.drop(cols[i])
        return df

    def model_the_output_table(self, pl, df, log, cols1, cols2):
        keys = list(log.keys())
        for i in range(0, len(keys)):
            val = log[keys[i]]
            index = 0
            try:
                index = cols1.index(val)
                df = self.reorder(df, i, val)
                df = df.rename({val: keys[i]})
                continue
            except:
                index = -1
            try:
                index = cols2.index(val)
                df = self.reorder(df, i, val)
                df = df.rename({val: keys[i]})
                continue
            except:
                df = df.with_columns(pl.lit(val).alias(keys[i]))
                df = self.reorder(df, i, keys[i])
        return df

    def extract_specific_columns(self, df, columns):
        names = '['
        for i in range(0,len(columns)):
            names = names + '"' + columns[i] + '",'
        names = names[:-1] + ']'
        return df.select(eval(names))

    def rename_df_columns(self, df, names):
        dic = {}
        old = df.columns
        for i in range(0,len(names)):
            dic[old[i]] = names[i]
        df = df.rename(dic)
        return df

    def gather_columns_values(self,pl,df):
        cols = list(df.columns)
        temp = '['
        for i in range(0,len(cols)):
            temp = temp + 'pl.col("'+cols[i]+'"),'
        df = df.with_columns(
                pl.concat_str(
                        eval((temp[:-1] + ']')),
                        separator=" ",
                        ).alias("Log"),)
        return df


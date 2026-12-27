from deepdiff import DeepDiff
from difflib import Differ
from datetime import datetime

class comparator:

	def convet_lists_to_dataframe(self, pl, lists, colnames):
		data = {}
		for i in range(0,len(lists)):
			data[colnames[i]] = lists[i]
		return pl.DataFrame(data)

	def join(self, left, right, leftcons, rightcons, method):
		result = left.join(right, left_on=leftcons,right_on=rightcons, how=method)
		return result

	def check_specific_value(self, pl, df, colname, operation, value, valname):
		df = df.with_columns(pl.lit(value).alias('value'))
		if operation in ['<', '<=', '>', '>=']:
			df = df.with_columns(pl.lit(int(value)).alias('value'))
			df = df.with_columns(pl.col(colname).replace({'nan': 0}))
			df = df.with_columns(pl.col(colname).cast(pl.Int32, strict=False))
		# expr = "pl.col('" + colname + "') " + operation + "'" + value + "'"
		expr = "pl.col('" + colname + "') " + operation + " df['value']"
		df = df.with_columns(
			pl.when(eval(expr))
			.then(pl.lit(1))
			.otherwise(pl.lit(-1))
			.alias(valname)
		)
		df = df.drop('value')
		return df

	def check_columns_with_specific(self, pl, df, expr, valname):
		df = df.with_columns(
			pl.when(eval(expr))
			.then(pl.lit(1))
			.otherwise(pl.lit(-1))
			.alias(valname)
		)
		return df

	def get_null(self, pl, df, li):
		df = df.with_columns(pl.col(li[0]).is_null().name.suffix("_isnull"))
		x = (li[0]+"_isnull")
		df = df.filter(pl.col(x) == True)
		#li.append(x)
		df = df.drop(x)
		return df

	def get_not_null(self, pl, df, li):
		df = df.with_columns(pl.col(li[0]).is_null().name.suffix("_isnull"))
		x = (li[0]+"_isnull")
		df = df.filter(pl.col(x) == False)
		#li.append(x)
		df = df.drop(x)
		return df

	def match_column_values_with_specific_regex(self, pl, df, columnname, regex):
		return df.select(
					[
						pl.col(columnname).str.extract(regex, 0).alias("matches"),
					]
				)

	def get_delta_config(self, file1, file2):
		diff = DeepDiff(file1, file2)
		return diff

	def compare_text_config(self, filelist1, filelist2, filename1, filename2):
		def check_date(date_string):
			# %a=Fri, %b=Aug, %d=21, %H:%M:%S.%f=19:57:26.627, %Z=UTC
			date_format = "%a %b %d %H:%M:%S.%f %Z"
			try:
				datetime.strptime(date_string, date_format)
				return True
			except ValueError:
				return False
		add = filename2 + "-change_configuration_added"
		remove = filename1 + "-change_configuration_removed"
		dic = {add: [], remove: []}
		for i in range(0, len(filelist1)):
			bool = check_date(filelist1[i])
			if not(bool):
				try:
					indx = filelist2.index(filelist1[i])
				except:
					li = dic.get(remove)
					li.append(filelist1[i])
					dic[remove] = li
		for i in range(0, len(filelist2)):
			bool = check_date(filelist2[i])
			if not(bool):
				try:
					indx = filelist1.index(filelist2[i])
				except:
					li = dic.get(add)
					li.append(filelist2[i])
					dic[add] = li
		if len(dic[add]) == 0 and len(dic[remove]) == 0:
			dic = {}
		return dic

	def get_difference_in_two_strings(self, old, new):
		oldRes, newRes = '', ''
		differ = Differ()
		for line in differ.compare(old.split("\n"), new.split("\n")):
			if line[0] == '-':
				oldRes += line[1:].strip(" ") + " "
			elif line[0] == '+':
				newRes += line[1:].strip(" ") + " "
		return [oldRes, newRes]

	def cast_type_columns(self, pl, df, columns, cast_type, prefix=''):
		for index, column in enumerate(columns):
			column = (column+prefix)
			df = df.with_columns(pl.col(column).cast(cast_type, strict=False))
		return df
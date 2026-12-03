# AI Disclosure
I used Claude Code to help increase the testcases using PyTest and complete the README. I also used Claude Code and 
Gemini as a pair programmer to help me figure out how some `pandas` methods work. Otherwise, I completed the
source code planning and implementation, along with the testcase planning myself.

For each library function I had AI explain to me, I tested using a print statement which allowed me to verify 
that the method operated correctly/as expected.

Ritesh Persaud

## Pandas Method Description
`pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig", index_col=False)`
- `pd` is the alias for `pandas`. I shortened it because that is the standard convention for using pandas
- `read_csv` is a method used to read data from a csv file
  - `path` is a variable containing the path to the files that `pandas` will read. I am using a variable for it 
  for simplicity, but you can also directly pass the path in the method
  - `dtype` forces `pandas` to capture each value as a string
  - `keep_default_na` assigns values that are typically considered null (N/A, NA, null, "") as `NaN`. By passing the 
  parameter as `False` I take whatever value is there as the true value rather than converting it
  - `encoding` is used to encode and decode the file (same as what we do with `with open()`)
  - `index_col` is a param that tells `pandas` whether to include the first column as an index column.

## Tests Description

### Test One
```python
def test_category_ranking_and_percentages(tmp_path):
    valid, _ = load(tmp_path, SMALL)
    # denominator = total expenses in the same currency (EUR 1000, USD 20)
    assert rows(analysis.category_percentages(valid)) == [
        ("EUR", "housing", 600.0, 1000.0, 60.0),
        ("EUR", "food", 400.0, 1000.0, 40.0),
        ("USD", "subscriptions", 20.0, 20.0, 100.0),
    ]
```
This test is used to determine the percentage of the total expenses for a currency a specific category accounts for 
1. This test will use the load test method to generate data (it takes a temporary path for testing and will write 
`SMALL` to the path before returning the contents of the file -- `SMALL` -- separated into "valid" data and "invalid" 
data based on the rules of `Transactions`). 
2. With the valid data it generates, it will call `category_percentages` to determine the percentage scores
3. Then, it will pass the values into the `rows` method to turn each into a tuple
4. Finally, the `assert` will determine if the list of rows returned from the `rows` method matches the inline list
   - Because we define the `SMALL` data earlier in the file, I was able to determine the expected values and define 
   them in line which allows the test to pass


### Test Two
```python
def test_filter_by_month_and_category(tmp_path):
    valid, _ = load(tmp_path, SMALL)
    assert list(analysis.filter_frame(valid, month="2026-10", category="food")["id"]) == ["a5"]
    assert list(analysis.filter_frame(valid, category="food")["id"]) == ["a3", "a5"]
```
This test is used to determine if the filters work as expected
1. First we load the data like the previous test
2. Then, we use `filter_frame` to filter out the data that does not match the month and categories defined
3. Next, we select the specific ids of the items passing the filter and turn it into a list
   - In this case, there is only a single item that passes (`a5`) and that value is checked against the assert
4. The second assert does a similar task as the previous, however, it removes the month filter
   - This results in the filter returning two items which is shown in the assertion having `a3` and `a5` as the 
   comparison
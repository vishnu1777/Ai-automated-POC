# JSONPath Usage Guide - SmartBear AlertSite

## Overview

JSONPath is a query language for JSON, similar to XPath for XML. AlertSite API endpoint monitors use JSONPath in assertions to specify JSON fields that need to be verified.

## JSONPath Notation

JSONPath expressions specify a path to an element (or set of elements) in a JSON structure. You can use three notation styles:

### Dot Notation
```
$.store.book[0].title
```

### Bracket Notation
```
$['store']['book'][0]['title']
```

### Mixed Notation
```
$['store'].book[0].title
```

**Note:** Dots are only used before property names not in brackets.

## Root Element

The leading `$` represents the root object or array and can be omitted:
- `$.foo.bar` and `foo.bar` are equivalent
- `$[0].status` and `[0].status` are equivalent

## Basic Syntax Elements

| Expression | Description |
|------------|-------------|
| `$` | The root object or array |
| `.property` | Selects the specified property in a parent object |
| `['property']` | Selects the specified property in a parent object. Use single quotes around the property name |
| `[n]` | Selects the n-th element from an array (0-based indexing) |
| `[index1,index2,…]` | Selects array elements with specified indexes. Returns a list |
| `..property` | Recursive descent - selects all properties with the given name |
| `*` | Wildcard - selects all elements in an object or array |
| `[start:end]` | Selects array elements from start index up to (but not including) end index |
| `[start:]` | Selects all elements from start until the end of the array |
| `[:n]` | Selects first n elements of an array |
| `[-n:]` | Selects last n elements of an array |
| `[?(expression)]` | Filter expression - selects elements matching the filter |
| `[(expression)]` | Script expression (e.g., `[(@.length-1)]` for last array item) |
| `@` | Current array item or object being processed |

## Array Slicing Examples

- `book[0:2]` - First two books
- `book[1:]` - All books except the first
- `book[:2]` - First two books
- `book[-1:]` - Last book
- `book[(@.length-1)]` - Last item using script expression

## Filter Expressions

Filters are logical expressions used to filter arrays. The `@` symbol represents the current item being processed.

### Basic Filter Syntax
```
$.store.book[?(@.price < 10)]
```

### Referencing Root Properties
```
$.store.book[?(@.price < $.expensive)]
```

### Property Existence Check
```
[?(@.isbn)]  // Matches all items that have the isbn property
```

## Filter Operators

| Operator | Description | Example |
|----------|-------------|---------|
| `==` | Equals to (strings in single quotes) | `[?(@.color=='red')]` |
| `!=` | Not equal to | `[?(@.color!='red')]` |
| `>` | Greater than | `[?(@.price > 10)]` |
| `>=` | Greater than or equal to | `[?(@.price >= 10)]` |
| `<` | Less than | `[?(@.price < 10)]` |
| `<=` | Less than or equal to | `[?(@.price <= 10)]` |
| `=~` | Regular expression match | `[?(@.author =~ /.*Tolkien/i)]` |
| `!` | Negation | `[?(!@.isbn)]` |
| `&&` | Logical AND | `[?(@.category=='fiction' && @.price < 10)]` |
| `\|\|` | Logical OR | `[?(@.category=='fiction' \|\| @.price < 10)]` |
| `in` | Value in list | `[?(@.size in ['M', 'L'])]` |
| `nin` | Value not in list | `[?(@.size nin ['M', 'L'])]` |
| `subsetof` | Array is subset of | `[?(@.sizes subsetof ['XS','S','M','L','XL'])]` |
| `contains` | String contains substring or array contains element | `[?(@.name contains 'Alex')]` |
| `size` | Array or string has specified length | `[?(@.name size 4)]` |
| `empty true` | Matches empty array or string | `[?(@.name empty true)]` |
| `empty false` | Matches non-empty array or string | `[?(@.name empty false)]` |

**Note:** Some operators are only supported by specific playback engines (TestEngine vs ReadyAPI 1.1).

## Example JSON Structure

```json
{
  "store": {
    "book": [
      {
        "category": "reference",
        "author": "Nigel Rees",
        "title": "Sayings of the Century",
        "price": 8.95
      },
      {
        "category": "fiction",
        "author": "Herman Melville",
        "title": "Moby Dick",
        "isbn": "0-553-21311-3",
        "price": 8.99
      },
      {
        "category": "fiction",
        "author": "J.R.R. Tolkien",
        "title": "The Lord of the Rings",
        "isbn": "0-395-19395-8",
        "price": 22.99
      }
    ],
    "bicycle": {
      "color": "red",
      "price": 19.95
    }
  },
  "expensive": 10
}
```

## Practical Examples

### Basic Property Access
| Expression | Result | Description |
|------------|--------|-------------|
| `$.store.*` | All direct properties of store | Non-recursive |
| `$.store.bicycle.color` | `"red"` | The bicycle color |
| `$.store..price` or `$..price` | `[8.95, 8.99, 22.99, 19.95]` | All price values |

### Array Operations
| Expression | Result | Description |
|------------|--------|-------------|
| `$.store.book[*]` or `$..book[*]` | All books | All book objects |
| `$..book[*].title` | `["Sayings of the Century", "Moby Dick", "The Lord of the Rings"]` | All book titles |
| `$..book[0]` | First book object | Single book |
| `$..book[0].title` | `"Sayings of the Century"` | First book title |

### Array Slicing
| Expression | Result | Description |
|------------|--------|-------------|
| `$..book[0,1].title` or `$..book[:2].title` | `["Sayings of the Century", "Moby Dick"]` | First two book titles |
| `$..book[-1:].title` or `$..book[(@.length-1)].title` | `["The Lord of the Rings"]` | Last book title |

### Filtering
| Expression | Result | Description |
|------------|--------|-------------|
| `$..book[?(@.author=='J.R.R. Tolkien')].title` | `["The Lord of the Rings"]` | Books by specific author |
| `$..book[?(@.isbn)]` | Books with ISBN | All books having isbn property |
| `$..book[?(!@.isbn)]` | Books without ISBN | All books missing isbn property |
| `$..book[?(@.price < 10)]` | Cheap books | Books under $10 |
| `$..book[?(@.price > $.expensive)]` | Expensive books | Books above threshold |
| `$..book[?(@.author =~ /.*Tolkien/i)]` | `["The Lord of the Rings"]` | Regex match (case-insensitive) |
| `$..book[?(@.category == 'fiction' \|\| @.category == 'reference')]` | Fiction and reference books | Multiple conditions |

### Wildcards
| Expression | Result | Description |
|------------|--------|-------------|
| `$..*` | All JSON structure members | Everything beneath root |

## Multiple Element Results

JSONPath queries can return lists of matching elements. For example:

### Input JSON:
```json
{
  "name": "Rose Kolodny",
  "phoneNumbers": [
    {
      "type": "home",
      "number": "954-555-1234"
    },
    {
      "type": "work", 
      "number": "754-555-5678"
    }
  ]
}
```

### Query and Result:
```
phoneNumbers[*].number
```
Returns: `[954-555-1234, 754-555-5678]`

**Note:** This is a comma-separated list, not a JSON array.

## Assertion Format for Lists

When using "equals" assertions against lists, specify expected values as:
```
[apples, 15, false, ["foo","bar"], {"status":"ok"}]
```

### Formatting Rules:
- Standalone strings without quotes (unless quotes are part of the value)
- JSON arrays and objects keep inner quotes but are minified
- Items separated by comma and one space

## Important Notes

1. **Case Sensitivity:** JSONPath expressions, including property names and values, are case-sensitive
2. **No Parent/Sibling Access:** Unlike XPath, JSONPath cannot access parent or sibling nodes
3. **Engine Compatibility:** Some operators are only supported by specific playback engines
4. **Leading $ Optional:** The root `$` can be omitted in most cases

## Testing JSONPath Syntax

### Options for Validation:
1. **ReadyAPI 1.9:** Create a test with JSONPath Match assertion
2. **Online Tool:** Use [jsonpath.herokuapp.com](http://jsonpath.herokuapp.com) (Jayway tab)
   - Note: Syntax may slightly differ from AlertSite implementation

## Advanced Use Cases

### Complex Filtering
```jsonpath
// Books that are either fiction or cost less than $10
$..book[?(@.category == 'fiction' || @.price < 10)]

// Books with specific sizes available
$..book[?(@.sizes subsetof ['XS','S','M','L','XL'])]

// Books with names containing specific text
$..book[?(@.author contains 'Tolkien')]

// Books with exactly 4-character titles
$..book[?(@.title size 4)]
```

### Property Existence and Emptiness
```jsonpath
// Items with non-empty descriptions
$..items[?(@.description empty false)]

// Items with empty tags array
$..items[?(@.tags empty true)]

// Items that have the optional field
$..items[?(@.optionalField)]
```

### Numeric Comparisons
```jsonpath
// Expensive items (greater than expensive threshold)
$..items[?(@.price > $.expensive)]

// Items in medium price range
$..items[?(@.price >= 10 && @.price <= 50)]

// Items with high ratings
$..items[?(@.rating >= 4.0)]
```

This guide covers all JSONPath syntax and usage patterns supported by SmartBear AlertSite for API endpoint monitoring and assertions.
# Multi-Agent PR Reviewer - Demo Report

Generated: 2026-05-20 10:58:40


---

# Code Review Report: Sample PR: insecure_flask_app

**PR**: local://demo/insecure_flask_app

## Summary

| Severity | Count |
|---------|-------|
| 🔴 CRITICAL | 9 |
| 🟠 HIGH | 4 |
| 🟡 MEDIUM | 1 |
| 🟢 LOW | 3 |

## Detailed Issues

### CRITICAL Severity

#### `src/api.py:87`

**Issue**: Command injection risk - shell command constructed from user input

**Why it matters**: Attackers can execute arbitrary commands on the system

**Suggested fix**: Avoid shell=True. Use argument lists: subprocess.run(['ls', '-la'], shell=False). Validate and sanitize all input.

*Reported by: security*

---

#### `src/auth.py:16`

**Issue**: Potential hardcoded password or secret detected

**Why it matters**: Credentials in code can be extracted from repositories and used for unauthorized access

**Suggested fix**: Move to environment variables: os.getenv('DB_PASSWORD')

*Reported by: security*

---

#### `src/auth.py:24`

**Issue**: SQL injection vulnerability - query built with string interpolation

**Why it matters**: User input can manipulate query logic, potentially extracting or modifying database content

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))

*Reported by: security*

---

#### `src/auth.py:24`

**Issue**: Potential SQL injection - string interpolation in query

**Why it matters**: SQL queries built with string formatting can be manipulated by attackers

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (id,))

*Reported by: security*

---

#### `src/auth.py:27`

**Issue**: SQL injection vulnerability - query built with string interpolation

**Why it matters**: User input can manipulate query logic, potentially extracting or modifying database content

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))

*Reported by: security*

---

#### `src/auth.py:70`

**Issue**: Potential command injection - subprocess with shell=True

**Why it matters**: Shell commands with user input can allow arbitrary code execution

**Suggested fix**: Use subprocess.run(['cmd', arg1, arg2]) without shell=True

*Reported by: security*

---

#### `src/db.py:48`

**Issue**: SQL injection vulnerability - query built with string interpolation

**Why it matters**: User input can manipulate query logic, potentially extracting or modifying database content

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))

*Reported by: security*

---

#### `src/db.py:51`

**Issue**: SQL injection vulnerability - query built with string interpolation

**Why it matters**: User input can manipulate query logic, potentially extracting or modifying database content

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))

*Reported by: security*

---

#### `src/db.py:58`

**Issue**: SQL injection vulnerability - query built with string interpolation

**Why it matters**: User input can manipulate query logic, potentially extracting or modifying database content

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))

*Reported by: security*

---

### HIGH Severity

#### `src/auth.py`

**Issue**: Authentication logic detected without security-focused tests

**Why it matters**: Security-critical code must have tests for valid/invalid credentials, token handling, and edge cases

**Suggested fix**: Add security tests:
```python
def test_login_success():
    ...
def test_login_invalid_credentials():
    ...
def test_token_expiration():
    ...
```

*Reported by: test*

---

#### `src/auth.py`

**Issue**: Database operations lack integration test coverage

**Why it matters**: Database operations can fail in unexpected ways; tests ensure data integrity and proper error handling

**Suggested fix**: Add database integration tests with fixtures that mock or use a test database

*Reported by: test*

---

#### `src/auth.py`

**Issue**: Potential N+1 query pattern

**Why it matters**: Database queries inside loops cause multiple round trips

**Suggested fix**: Batch queries using WHERE id IN (...) or use JOIN

*Reported by: performance*

---

#### `src/db.py:58`

**Issue**: Weak cryptographic hash algorithm (MD5/SHA1)

**Why it matters**: These algorithms are cryptographically broken and unsuitable for security purposes

**Suggested fix**: Use hashlib.sha256() or hashlib.sha3_256() for hashing, bcrypt or argon2 for passwords

*Reported by: security*

---

### MEDIUM Severity

#### `src/auth.py`

**Issue**: External API calls without caching

**Why it matters**: Repeated API calls add latency and may hit rate limits

**Suggested fix**: Add response caching with TTL: @cache(ttl=300)

*Reported by: performance*

---

### LOW Severity

#### `None:18`

**Issue**: Function 'verify_password' lacks docstring

**Why it matters**: Public functions should be documented so other developers understand their purpose, parameters, and return values

**Suggested fix**: """Brief description of verify_password.

Args:
    param1: Description of param1
    param2: Description of param2

Returns:
    Description of return value

Raises:
    ExceptionType: When this exception is raised
"""

*Reported by: documentation*

---

#### `None:58`

**Issue**: Line exceeds 120 characters

**Why it matters**: Long lines reduce readability and make code harder to review

**Suggested fix**: Split line or extract to variable/function

*Reported by: code_quality*

---

#### `src/auth.py`

**Issue**: New public API lacks documentation

**Why it matters**: Undocumented APIs make it harder for other developers to integrate

**Suggested fix**: Add docstrings with parameters, return types, and examples

*Reported by: documentation*

---

*Report generated by Multi-Agent PR Reviewer*

---

# Code Review Report: Sample PR: realistic_business_app

**PR**: local://demo/realistic_business_app

## Summary

| Severity | Count |
|---------|-------|
| 🔴 CRITICAL | 3 |
| 🟠 HIGH | 3 |
| 🟡 MEDIUM | 1 |
| 🟢 LOW | 1 |

## Detailed Issues

### CRITICAL Severity

#### `src/orders.py:65`

**Issue**: SQL injection vulnerability - query built with string interpolation

**Why it matters**: User input can manipulate query logic, potentially extracting or modifying database content

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))

*Reported by: security*

---

#### `src/orders.py:77`

**Issue**: SQL injection vulnerability - query built with string interpolation

**Why it matters**: User input can manipulate query logic, potentially extracting or modifying database content

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))

*Reported by: security*

---

#### `src/payment.py:61`

**Issue**: Potential SQL injection - string interpolation in query

**Why it matters**: SQL queries built with string formatting can be manipulated by attackers

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (id,))

*Reported by: security*

---

### HIGH Severity

#### `src/payment.py`

**Issue**: Authentication logic detected without security-focused tests

**Why it matters**: Security-critical code must have tests for valid/invalid credentials, token handling, and edge cases

**Suggested fix**: Add security tests:
```python
def test_login_success():
    ...
def test_login_invalid_credentials():
    ...
def test_token_expiration():
    ...
```

*Reported by: test*

---

#### `src/payment.py`

**Issue**: Database operations lack integration test coverage

**Why it matters**: Database operations can fail in unexpected ways; tests ensure data integrity and proper error handling

**Suggested fix**: Add database integration tests with fixtures that mock or use a test database

*Reported by: test*

---

#### `src/payment.py`

**Issue**: Potential N+1 query pattern

**Why it matters**: Database queries inside loops cause multiple round trips

**Suggested fix**: Batch queries using WHERE id IN (...) or use JOIN

*Reported by: performance*

---

### MEDIUM Severity

#### `None:61`

**Issue**: Large data loaded without pagination or streaming

**Why it matters**: Can cause memory exhaustion and out-of-memory errors with large datasets

**Suggested fix**: Use pagination or streaming:
```python
# Use cursor-based pagination
for chunk in query.yield_per(1000):
    process(chunk)
```

*Reported by: performance*

---

### LOW Severity

#### `src/payment.py`

**Issue**: New public API lacks documentation

**Why it matters**: Undocumented APIs make it harder for other developers to integrate

**Suggested fix**: Add docstrings with parameters, return types, and examples

*Reported by: documentation*

---

*Report generated by Multi-Agent PR Reviewer*

---

# Code Review Report: Sample PR: performance_issues

**PR**: local://demo/performance_issues

## Summary

| Severity | Count |
|---------|-------|
| 🔴 CRITICAL | 4 |
| 🟠 HIGH | 5 |
| 🟡 MEDIUM | 4 |
| 🟢 LOW | 1 |

## Detailed Issues

### CRITICAL Severity

#### `src/queries.py:39`

**Issue**: SQL injection vulnerability - query built with string interpolation

**Why it matters**: User input can manipulate query logic, potentially extracting or modifying database content

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))

*Reported by: security*

---

#### `src/queries.py:44`

**Issue**: SQL injection vulnerability - query built with string interpolation

**Why it matters**: User input can manipulate query logic, potentially extracting or modifying database content

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))

*Reported by: security*

---

#### `src/queries.py:50`

**Issue**: SQL injection vulnerability - query built with string interpolation

**Why it matters**: User input can manipulate query logic, potentially extracting or modifying database content

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))

*Reported by: security*

---

#### `src/utils.py:39`

**Issue**: Potential SQL injection - string interpolation in query

**Why it matters**: SQL queries built with string formatting can be manipulated by attackers

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (id,))

*Reported by: security*

---

### HIGH Severity

#### `None:14`

**Issue**: New function 'process_items' lacks unit test coverage

**Why it matters**: Untested code may contain bugs that go undetected, especially in production

**Suggested fix**: Add a unit test for process_items:
```python
def test_process_items():
    # Arrange
    ...
    # Act
    result = process_items(...)
    # Assert
    assert result == expected
```

*Reported by: test*

---

#### `None:58`

**Issue**: New function 'fetch_user_data' lacks unit test coverage

**Why it matters**: Untested code may contain bugs that go undetected, especially in production

**Suggested fix**: Add a unit test for fetch_user_data:
```python
def test_fetch_user_data():
    # Arrange
    ...
    # Act
    result = fetch_user_data(...)
    # Assert
    assert result == expected
```

*Reported by: test*

---

#### `src/queries.py:37`

**Issue**: New function 'get_user_orders' lacks unit test coverage

**Why it matters**: Untested code may contain bugs that go undetected, especially in production

**Suggested fix**: Add a unit test for get_user_orders:
```python
def test_get_user_orders():
    # Arrange
    ...
    # Act
    result = get_user_orders(...)
    # Assert
    assert result == expected
```

*Reported by: test*

---

#### `src/utils.py`

**Issue**: Database operations lack integration test coverage

**Why it matters**: Database operations can fail in unexpected ways; tests ensure data integrity and proper error handling

**Suggested fix**: Add database integration tests with fixtures that mock or use a test database

*Reported by: test*

---

#### `src/utils.py`

**Issue**: Potential N+1 query pattern

**Why it matters**: Database queries inside loops cause multiple round trips

**Suggested fix**: Batch queries using WHERE id IN (...) or use JOIN

*Reported by: performance*

---

### MEDIUM Severity

#### `None:44`

**Issue**: Large data loaded without pagination or streaming

**Why it matters**: Can cause memory exhaustion and out-of-memory errors with large datasets

**Suggested fix**: Use pagination or streaming:
```python
# Use cursor-based pagination
for chunk in query.yield_per(1000):
    process(chunk)
```

*Reported by: performance*

---

#### `src/queries.py:39`

**Issue**: Large data loaded without pagination or streaming

**Why it matters**: Can cause memory exhaustion and out-of-memory errors with large datasets

**Suggested fix**: Use pagination or streaming:
```python
# Use cursor-based pagination
for chunk in query.yield_per(1000):
    process(chunk)
```

*Reported by: performance*

---

#### `src/utils.py`

**Issue**: Business logic added without corresponding test file

**Why it matters**: New functionality without tests increases the risk of bugs reaching production

**Suggested fix**: Create test file: tests/test_<module>.py with comprehensive test cases

*Reported by: test*

---

#### `src/utils.py`

**Issue**: External API calls without caching

**Why it matters**: Repeated API calls add latency and may hit rate limits

**Suggested fix**: Add response caching with TTL: @cache(ttl=300)

*Reported by: performance*

---

### LOW Severity

#### `src/utils.py`

**Issue**: New public API lacks documentation

**Why it matters**: Undocumented APIs make it harder for other developers to integrate

**Suggested fix**: Add docstrings with parameters, return types, and examples

*Reported by: documentation*

---

*Report generated by Multi-Agent PR Reviewer*

---

# Code Review Report: Sample PR: missing_tests

**PR**: local://demo/missing_tests

## Summary

| Severity | Count |
|---------|-------|
| 🔴 CRITICAL | 2 |
| 🟠 HIGH | 4 |
| 🟡 MEDIUM | 3 |
| 🟢 LOW | 2 |

## Detailed Issues

### CRITICAL Severity

#### `src/api.py:17`

**Issue**: SQL injection vulnerability - query built with string interpolation

**Why it matters**: User input can manipulate query logic, potentially extracting or modifying database content

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))

*Reported by: security*

---

#### `src/api.py:17`

**Issue**: Potential SQL injection - string interpolation in query

**Why it matters**: SQL queries built with string formatting can be manipulated by attackers

**Suggested fix**: Use parameterized queries: cursor.execute('SELECT * FROM users WHERE id = ?', (id,))

*Reported by: security*

---

### HIGH Severity

#### `None:61`

**Issue**: New function 'validate_email' lacks unit test coverage

**Why it matters**: Untested code may contain bugs that go undetected, especially in production

**Suggested fix**: Add a unit test for validate_email:
```python
def test_validate_email():
    # Arrange
    ...
    # Act
    result = validate_email(...)
    # Assert
    assert result == expected
```

*Reported by: test*

---

#### `src/api.py`

**Issue**: Database operations lack integration test coverage

**Why it matters**: Database operations can fail in unexpected ways; tests ensure data integrity and proper error handling

**Suggested fix**: Add database integration tests with fixtures that mock or use a test database

*Reported by: test*

---

#### `src/api.py`

**Issue**: Potential N+1 query pattern

**Why it matters**: Database queries inside loops cause multiple round trips

**Suggested fix**: Batch queries using WHERE id IN (...) or use JOIN

*Reported by: performance*

---

#### `src/utils.py:55`

**Issue**: New function 'calculate_total' lacks unit test coverage

**Why it matters**: Untested code may contain bugs that go undetected, especially in production

**Suggested fix**: Add a unit test for calculate_total:
```python
def test_calculate_total():
    # Arrange
    ...
    # Act
    result = calculate_total(...)
    # Assert
    assert result == expected
```

*Reported by: test*

---

### MEDIUM Severity

#### `None:17`

**Issue**: Large data loaded without pagination or streaming

**Why it matters**: Can cause memory exhaustion and out-of-memory errors with large datasets

**Suggested fix**: Use pagination or streaming:
```python
# Use cursor-based pagination
for chunk in query.yield_per(1000):
    process(chunk)
```

*Reported by: performance*

---

#### `src/api.py`

**Issue**: Business logic added without corresponding test file

**Why it matters**: New functionality without tests increases the risk of bugs reaching production

**Suggested fix**: Create test file: tests/test_<module>.py with comprehensive test cases

*Reported by: test*

---

#### `src/api.py`

**Issue**: External API calls without caching

**Why it matters**: Repeated API calls add latency and may hit rate limits

**Suggested fix**: Add response caching with TTL: @cache(ttl=300)

*Reported by: performance*

---

### LOW Severity

#### `src/api.py`

**Issue**: New public API lacks documentation

**Why it matters**: Undocumented APIs make it harder for other developers to integrate

**Suggested fix**: Add docstrings with parameters, return types, and examples

*Reported by: documentation*

---

#### `src/utils.py:55`

**Issue**: Function 'calculate_total' lacks docstring

**Why it matters**: Public functions should be documented so other developers understand their purpose, parameters, and return values

**Suggested fix**: """Brief description of calculate_total.

Args:
    param1: Description of param1
    param2: Description of param2

Returns:
    Description of return value

Raises:
    ExceptionType: When this exception is raised
"""

*Reported by: documentation*

---

*Report generated by Multi-Agent PR Reviewer*
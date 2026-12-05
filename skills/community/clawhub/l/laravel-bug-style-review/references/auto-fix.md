# 自动修复策略

对于 confidence 为"高"的问题，输出修复代码示例。

### SQL 注入 → 白名单校验
```php
// ❌
->orderByRaw($request->sort . ' ' . $request->direction)
// ✅
$allowedSorts = ['created_at', 'id'];
$direction = in_array($request->direction, ['asc', 'desc']) ? $request->direction : 'asc';
$sort = in_array($request->sort, $allowedSorts) ? $request->sort : 'created_at';
->orderBy($sort, $direction)
SHA1 密码 → Hash::make
// ❌
$user->password = sha1($request->password);
// ✅
$user->password = Hash::make($request->password);
find → findOrFail
// ❌
$user = User::find($id);
// ✅
$user = User::findOrFail($id);

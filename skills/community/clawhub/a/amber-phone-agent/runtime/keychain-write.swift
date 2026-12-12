// Secret input arrives through stdin, never command-line arguments or temporary files.
import Foundation
import Security
let input = FileHandle.standardInput.readDataToEndOfFile()
do {
    guard let fields = try JSONSerialization.jsonObject(with: input) as? [String: String],
          let service = fields["service"], let account = fields["account"], let value = fields["value"] else { exit(1) }
    let item: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
        kSecAttrService as String: service, kSecAttrAccount as String: account,
        kSecValueData as String: Data(value.utf8),
        kSecAttrAccessible as String: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly]
    // Never overwrite another installation's credential.
    let status = SecItemAdd(item as CFDictionary, nil)
    if status != errSecSuccess { exit(1) }
} catch { exit(1) }

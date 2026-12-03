// FR-01 / AI-03: bundled blocklist of very common passwords (checked case-insensitively).
// Mostly entries of 10+ characters, since shorter ones are already rejected by the length rule.
const LIST = `
1234567890 0123456789 12345678910 1234567891 0987654321 9876543210 1111111111 0000000000 2222222222 1212121212
1122334455 1q2w3e4r5t 1q2w3e4r5t6y q1w2e3r4t5 qwertyuiop qwertyuiop1 asdfghjkl1 zxcvbnm123 1qaz2wsx3edc qazwsxedc123
password12 password123 password1234 password12345 passw0rd123 p@ssword123 p@ssw0rd123 password!! password1! mypassword1
mypassword123 letmein123 letmein1234 welcome123 welcome1234 welcome2024 welcome2025 welcome2026 iloveyou12 iloveyou123
sunshine123 princess123 football123 baseball123 basketball soccer1234 superman123 batman1234 dragon1234 monkey1234
starwars123 pokemon123 minecraft1 minecraft123 abcdefghij abcdefg123 abc1234567 abcd123456 abc123456789 a1b2c3d4e5
qwerty1234 qwerty12345 qwerty123456 qwertyuiop123 asdfghjkl123 asdf123456 zaq12wsxcv trustno1234 changeme123 changeme1234
administrator admin12345 admin123456 adminadmin root123456 test123456 testtest12 guest12345 user123456 login12345
secret1234 secret12345 master1234 shadow1234 michael123 jennifer123 jordan2323 hunter1234 freedom123 whatever123
computer12 internet123 samsung123 iphone1234 google1234 facebook123 linkedin123 1234qwerty 123456789a 123456789q
123456abc 12345678910a azertyuiop 123123123123 7777777777 5555555555 9999999999 6666666666 3333333333 4444444444
summer2024 summer2025 summer2026 winter2025 spring2026 autumn2025 january2026 december2026 splitsafe1 splitsafe123
`;
export const COMMON_PASSWORDS = new Set(LIST.split(/\s+/).filter(Boolean));

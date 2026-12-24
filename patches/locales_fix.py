# Adds the missing languages (Brightlink's 20) to src/lib/i18n/config.ts, so each one is translated into its own
# language (a language missing here was "translated" into English).
import re, sys
ENTRY = {
 'fa': "  { code: 'fa', name: 'Persian', native: 'فارسی', dir: 'rtl', flag: '🇮🇷', google: 'fa', htmlLang: 'fa' },",
 'it': "  { code: 'it', name: 'Italian', native: 'Italiano', dir: 'ltr', flag: '🇮🇹', google: 'it', deepl: 'IT', htmlLang: 'it' },",
 'pt': "  { code: 'pt', name: 'Portuguese', native: 'Português', dir: 'ltr', flag: '🇵🇹', google: 'pt', deepl: 'PT-PT', htmlLang: 'pt' },",
 'nl': "  { code: 'nl', name: 'Dutch', native: 'Nederlands', dir: 'ltr', flag: '🇳🇱', google: 'nl', deepl: 'NL', htmlLang: 'nl' },",
 'pl': "  { code: 'pl', name: 'Polish', native: 'Polski', dir: 'ltr', flag: '🇵🇱', google: 'pl', deepl: 'PL', htmlLang: 'pl' },",
 'id': "  { code: 'id', name: 'Indonesian', native: 'Bahasa Indonesia', dir: 'ltr', flag: '🇮🇩', google: 'id', deepl: 'ID', htmlLang: 'id' },",
 'ja': "  { code: 'ja', name: 'Japanese', native: '日本語', dir: 'ltr', flag: '🇯🇵', google: 'ja', deepl: 'JA', htmlLang: 'ja' },",
 'ko': "  { code: 'ko', name: 'Korean', native: '한국어', dir: 'ltr', flag: '🇰🇷', google: 'ko', deepl: 'KO', htmlLang: 'ko' },",
 'bn': "  { code: 'bn', name: 'Bengali', native: 'বাংলা', dir: 'ltr', flag: '🇧🇩', google: 'bn', htmlLang: 'bn' },",
 'uk': "  { code: 'uk', name: 'Ukrainian', native: 'Українська', dir: 'ltr', flag: '🇺🇦', google: 'uk', deepl: 'UK', htmlLang: 'uk' },",
 'kk': "  { code: 'kk', name: 'Kazakh', native: 'Қазақша', dir: 'ltr', flag: '🇰🇿', google: 'kk', htmlLang: 'kk' },",
}
p = sys.argv[1]
s = open(p, encoding='utf8').read()
have = set(re.findall(r"\{ code: '([a-z]+)'", s))
add = [c for c in ENTRY if c not in have]
if not add: print(p, 'nothing to add'); sys.exit()
i = s.index('export const LOCALES')
j = s.index('\n];', i)
s = s[:j] + '\n' + '\n'.join(ENTRY[c] for c in add) + s[j:]
m = re.search(r"export type Locale =([\s\S]*?);", s)
union = m.group(1)
extra = ''.join(f" | '{c}'" for c in add if f"'{c}'" not in union)
s = s[:m.end(1)] + extra + s[m.end(1):]
open(p, 'w', encoding='utf8').write(s)
print(p, 'added', ' '.join(add))

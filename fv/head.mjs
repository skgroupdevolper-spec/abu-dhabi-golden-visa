// Extra translator for familyvisauae.com: works on the auto languages from the END of the list while the admin's
// own languageStep works from the front, so several languages are translated at the same time.
// Same functions and rules as the admin (only untranslated text, overwrite off). The admin still decides when a
// language is complete and publishes it. Run: node --env-file=admin.env lang-worker.mjs [parallel]
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { insightsStatus, translateAllPosts } from './posts.mjs';
import { pageStatus, translatePage } from './translate.mjs';
void crypto;
const HERE = path.dirname(fileURLToPath(import.meta.url));
const SRC = process.env.SRC || path.resolve(HERE, '..');

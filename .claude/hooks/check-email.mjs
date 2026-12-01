#!/usr/bin/env node
import { spawnSync } from 'child_process';
import { readFileSync } from 'fs';

const data = JSON.parse(readFileSync(0, 'utf8'));
const filePath = data.tool_input?.file_path ?? '';

if (!/(?:^|\/)campaigns\//.test(filePath)) {
  process.exit(0);
}

const result = spawnSync('mailroom', ['check', filePath], {
  encoding: 'utf8',
  stdio: ['inherit', 'pipe', 'pipe'],
});

if (result.status !== 0) {
  const output = (result.stdout + result.stderr).trim();
  process.stderr.write(output + '\n');
  process.exit(2);
}

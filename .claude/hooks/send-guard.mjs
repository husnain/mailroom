#!/usr/bin/env node
import { spawnSync } from 'child_process';
import { readFileSync } from 'fs';

const input = readFileSync(0, 'utf8');

const result = spawnSync('mailroom-guard', [], {
  input,
  encoding: 'utf8',
  stdio: ['pipe', 'inherit', 'inherit'],
});

process.exit(result.status ?? 0);

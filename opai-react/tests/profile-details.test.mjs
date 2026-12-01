import test from 'node:test';
import assert from 'node:assert/strict';
import { normalizeDetails, validateDetails, GROUPS } from '../src/account/profileDetails.js';
test('empty details are optional and unknown fields ignored', () => {
  const result = normalizeDetails({user_id:'other', phone:123, bio:' hi '});
  assert.equal(result.bio,'hi'); assert.equal(result.phone,''); assert.equal(result.user_id,undefined);
  assert.equal(Object.keys(result).length,GROUPS.flatMap(g=>g.fields).length);
});
test('length and select options normalized', () => {
  assert.equal(normalizeDetails({bio:'x'.repeat(800),year:'invalid'}).bio.length,600);
  assert.equal(normalizeDetails({year:'invalid'}).year,'');
});
test('valid details save; unsafe links and invalid year rejected', () => {
  assert.equal(validateDetails({github:'https://github.com/test',graduation:'2029'}).graduation,'2029');
  assert.throws(()=>validateDetails({portfolio:'javascript:alert(1)'}));
  assert.throws(()=>validateDetails({linkedin:'https://a:b@example.com'}));
  assert.throws(()=>validateDetails({graduation:'abcd'}));
  assert.doesNotThrow(()=>validateDetails({}));
});

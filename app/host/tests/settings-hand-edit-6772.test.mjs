// #6772: the model's settings file is also edited by hand (Expert settings > Open settings file: "env": {"QUASAR_HC_Q8_TC": "0", ...}). The settings panel loads the values when it
// opens and saves the WHOLE form back, so an entry added to the file while the panel was open was written over by the old values. The panel now sends what it loaded as `base`;
// only what the person changed in the panel is written.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {nativeFixture} from './helpers/native-fixture.mjs';
import {mergeEnvChanges} from '../server/native-settings.mjs';

const handEdit=(path,env,extra={})=>{const c=JSON.parse(readFileSync(path,'utf8'));writeFileSync(path,JSON.stringify({...c,env:{...(c.env??{}),...env},...extra}));};

test('the pure merge: the changes of the form go onto the file as it is now',()=>{
  const out=mergeEnvChanges({QUASAR_A:'1',QUASAR_B:'2'},{QUASAR_A:'1'},{QUASAR_A:'1',QUASAR_HC_Q8_TC:'0',PATH:'/x'});
  assert.deepEqual(out,{QUASAR_A:'1',QUASAR_B:'2',QUASAR_HC_Q8_TC:'0'},'B is added by the form, the hand-added flag stays, PATH is not a QUASAR_ name (restoreNativeEnv keeps it from the file)');
  assert.deepEqual(mergeEnvChanges({QUASAR_A:'1'},{QUASAR_A:'1',QUASAR_B:'2'},{QUASAR_A:'1',QUASAR_B:'2',QUASAR_C:'3'}),{QUASAR_A:'1',QUASAR_C:'3'},'a flag the form removed is removed');
});

test('an env flag added to the file while the panel was open survives a save from the stale panel',async()=>{
  const f=nativeFixture();try{
    const path=join(f.repo,'quasar-iq2_xs.json');await f.control.refresh();
    const loaded=f.control.settings('iq2_xs').values;                       // the panel opens
    handEdit(path,{QUASAR_HC_Q8_TC:'0',QUASAR_HC_Q8_BF16TC:'0'},{my_own_key:'kept'});   // Open settings file: the person adds the workaround
    f.control.save('iq2_xs',{values:{...loaded,parallel:2},base:loaded}); // the stale panel saves one changed option
    const saved=JSON.parse(readFileSync(path,'utf8'));
    assert.equal(saved.parallel,2);
    assert.equal(saved.env.QUASAR_HC_Q8_TC,'0');
    assert.equal(saved.env.QUASAR_HC_Q8_BF16TC,'0');
    assert.equal(saved.my_own_key,'kept');
  }finally{await f.cleanup();}
});

test('without a base (an older page) the whole form is written, as before; with one, a changed env flag and a removed one still work',async()=>{
  const f=nativeFixture();try{
    const path=join(f.repo,'quasar-iq2_xs.json');handEdit(path,{QUASAR_ONE:'1',QUASAR_TWO:'2'});await f.control.refresh();
    const loaded=f.control.settings('iq2_xs').values;
    handEdit(path,{QUASAR_HAND:'h'});
    f.control.save('iq2_xs',{values:{...loaded,env:{...loaded.env,QUASAR_ONE:'9',QUASAR_NEW:'n'}}});     // no base: the form wins
    assert.equal(JSON.parse(readFileSync(path,'utf8')).env.QUASAR_HAND,undefined);
  }finally{await f.cleanup();}
  const g=nativeFixture();try{
    const path=join(g.repo,'quasar-iq2_xs.json');handEdit(path,{QUASAR_ONE:'1',QUASAR_TWO:'2'});await g.control.refresh();
    const loaded=g.control.settings('iq2_xs').values;
    handEdit(path,{QUASAR_HAND:'h'});
    const form={...loaded.env,QUASAR_ONE:'9',QUASAR_NEW:'n'};delete form.QUASAR_TWO;
    g.control.save('iq2_xs',{values:{...loaded,env:form},base:loaded});
    const env=JSON.parse(readFileSync(path,'utf8')).env;
    assert.equal(env.QUASAR_ONE,'9');assert.equal(env.QUASAR_NEW,'n');assert.equal(env.QUASAR_TWO,undefined);assert.equal(env.QUASAR_HAND,'h');
  }finally{await g.cleanup();}
});

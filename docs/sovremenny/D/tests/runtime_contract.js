#!/usr/bin/env node
/* SOV_D narrow deterministic contract gate.
 *
 * This executes the actual checked-in sov_d_runtime.js in an isolated VM with
 * inert host adapters.  It does not approximate the launcher state machine or
 * the 3R90 allocator in a second implementation. Browser/natural-combat
 * tests remain separate gates.
 */
'use strict';

const fs=require('fs');
const path=require('path');
const vm=require('vm');

const here=__dirname;
const runtimePath=path.resolve(here,'..','sov_d_runtime.js');
if(!fs.existsSync(runtimePath)){
  process.stdout.write(JSON.stringify({schema:'AEGIS_SOV_D_RUNTIME_CONTRACT_GATE_1',status:'NOT_RUN',reason:'RUNTIME_SOURCE_MISSING'})+'\n');
  process.exit(2);
}
const source=fs.readFileSync(runtimePath,'utf8');
const checks={};
const details={};
const assert=(name,value,detail=null)=>{checks[name]=!!value;if(detail!==null)details[name]=detail;};

// Only names evaluated by the narrow functions below need behaviour.  The
// rest are inert to make accidental hidden dependencies fail loudly.
const context={
  console,Math,JSON,Object,Array,Map,Set,Uint8Array,Float64Array,
  performance:{now:()=>0},window:{},
  simStepCounter:0,SIM_FIXED_DT:1/60,BATTLESPACE_SEED:1,OWN_ALT_M:0,
  ENGAGEMENT_RUNTIME:{ships:new Map(),world:{navalWeaponSerialD:0}},
  angNorm:a=>Math.atan2(Math.sin(a),Math.cos(a)),
  clamp:(x,a,b)=>Math.max(a,Math.min(b,x)),
  worldToMeters:x=>Number(x),metersToWorld:x=>Number(x),
  worldSpeedToMps:x=>Number(x),mpsToWorldSpeed:x=>Number(x),
  normalizeTrackOperatorIdentityA3:x=>String(x??'UNKNOWN'),
  trackCovarianceMetrics:tr=>({posSigmaM:Number(tr.positionSigmaM??10),altSigmaM:Number(tr.altitudeSigmaM??12),velSigmaMps:Number(tr.velocitySigmaMps??.2)}),
  shipEquipmentOfflineV1:()=>false,shipSystemDamageB:()=>0,
  observerHealthC:()=>1,
  emconEquipmentDecisionB:()=>({allowed:true,emissionActive:true,reason:null}),
  emconConsumerAllowsB:()=>true,
  heloFriendlyIffEvidenceE:()=>false,
  networkProtectionG:()=>null,
  observerC:()=>({enabled:{},rotors:{}}),
  resolveShipProfile:()=>({revision:'SOV_D_M22_9M38_1'}),
  sovHullA:()=>true,
  ownerTrackKeyD:(owner,track)=>owner+':'+track,
  tagWorldEntityOwnershipV48Wip11A:()=>{},
  initializeMissileV1:()=>{},
  ownerPointStateD:(r,p)=>({xM:Number(p.x)||0,yM:Number(p.y)||0,zM:Number(p.z)||0,vxMps:0,vyMps:0,vzMps:0}),
  shipBodyFrameB:()=>({
    vectorToBody:v=>({...v}),vectorToWorld:v=>({...v}),
    pointToWorld:p=>({...p})
  }),
  sovCPointStateC:(r,p)=>({xM:Number(p.x)||0,yM:Number(p.y)||0,zM:Number(p.z)||0,vxMps:0,vyMps:0,vzMps:0}),
  sovCBodyAnglesC:(r,o,t)=>{const x=t.x-o.x,y=t.y-o.y,z=t.z-o.z;return {az:Math.atan2(y,x),el:Math.atan2(z,Math.hypot(x,y)),rangeM:Math.hypot(x,y,z)};},
  sovCPrepareWeaponsC:()=>({}),sovCStepC:()=>{},
  sovDisabledCombatA:x=>x,
  navalMissileContactD:()=>{},updateMissile:()=>{},
  atob:s=>Buffer.from(s,'base64').toString('binary')
};
vm.createContext(context);

const testBody=`
(()=>{
 const out={};
 // Public/profile anchors.
 out.spec={
  id:SOV_D_9M38_SPEC.id,mass:SOV_D_9M38_SPEC.launchMassKg,
  length:SOV_D_9M38_SPEC.lengthM,clearanceLength:SOV_D_9M38_SPEC.clearanceLengthM,
  diameter:SOV_D_9M38_SPEC.bodyDiameterM,span:SOV_D_9M38_SPEC.controlSpanM,
  warhead:SOV_D_9M38_SPEC.warheadMassKg,burn:SOV_D_9M38_SPEC.publicBurnTimeS,
  guidance:SOV_D_9M38_SPEC.guidanceLaw,midcourse:SOV_D_9M38_SPEC.midcourse,
  terminal:SOV_D_9M38_SPEC.terminal
 };
 out.reloadDuration=SOV_D_LAUNCHER_SPEC.reloadPhases.reduce((n,q)=>n+q.durationS,0);
 const a=sovDLauncherNewD(SOV_D_LAUNCHERS[0]),b=sovDLauncherNewD(SOV_D_LAUNCHERS[1]);
 const state={events:[]};
 sovDStartReloadD(state,a);sovDStartReloadD(state,b);
 sovDAdvanceReloadD(state,a,12);sovDAdvanceReloadD(state,b,5.75);
 out.independent={
  a:{ready:a.readyRound,magazine:a.magazineRounds,state:a.state,elapsed:a.reloadElapsedS},
  b:{ready:b.readyRound,magazine:b.magazineRounds,state:b.state,elapsed:b.reloadElapsedS},
  initialTotal:SOV_D_LAUNCHERS.map(sovDLauncherNewD).reduce((n,q)=>n+q.magazineRounds+(q.readyRound?1:0),0)
 };
 sovDAdvanceReloadD(state,b,6.25);
 out.secondComplete={ready:b.readyRound,magazine:b.magazineRounds,state:b.state,elapsed:b.reloadElapsedS};

 const ship={entityId:'SOV_TEST',profileId:'SOVREMENNY_956',executionState:'PHYSICAL_ACTIVE',
  navigation:{vx:0,vy:0,heading:0},flooding:{readDamage:()=>0},
  combatSystem:{trackManager:{tracks:new Map()}},
  weapons:{executionD:{sam:[],sovM22D:null}},mass:{markWeaponsDirty:()=>{}}};
 const ds={events:[],directors:SOV_D_DIRECTORS.map(sovDDirectorNewD),launchers:[],launched:0};
 ship.weapons.executionD.sovM22D=ds;
	 out.maskMissing=sovDMaskClearD('NO_SUCH_SOURCE',0,0);
	 sovDMaskClearD=()=>true;
 const assigned=[];
 for(let id=1;id<=7;id++){
	  ship.combatSystem.trackManager.tracks.set(id,{trackId:id,trackNumber:id,confirmed:true,sensorDetected:true,sensorAge:.1,x:12000+id*10,y:id*20,z:1200,vx:-220,vy:0,vz:0,_kfP:Array(36).fill(0),identity:'HOSTILE',domain:'AIR',classification:'AIR'});
  const q=sovDAssignDirectorD(ship,ds,id);assigned.push({ok:q.ok,reason:q.reason??null,director:q.director?.id??null});
 }
 out.channels={count:ds.directors.length,assigned};

 const track={trackId:77,trackNumber:707,confirmed:true,sensorDetected:true,sensorAge:.2,
  x:12000,y:-500,z:1200,vx:-220,vy:3,vz:0,_kfP:Array(36).fill(0),
  positionSigmaM:16,altitudeSigmaM:25,velocitySigmaMps:.4,
  sensorSource:'MR710_TRACK',identity:'HOSTILE',domain:'AIR',
  truthEntity:{id:'FORBIDDEN'},entityId:'FORBIDDEN',actualX:123};
 ship.combatSystem.trackManager.tracks.set(77,track);
 const dto=sovDTrackStateD(ship,77);
 out.dto=dto;
 out.dtoKeys=dto?Object.keys(dto).sort():[];
 out.dtoJson=JSON.stringify(dto);
 // D4 consumes only a natural observer-track shape and reaches the existing
 // queue with an internal one-tick authority token.  Geometry is isolated here
 // because the offline mask itself has a separate deterministic gate.
 const makeAutoShip=(id='SOV_AUTO')=>{
  const auto={entityId:id,profileId:'SOVREMENNY_956',executionState:'PHYSICAL_ACTIVE',
   navigation:{vx:0,vy:0,heading:0},flooding:{readDamage:()=>0},
   combatSystem:{trackManager:{tracks:new Map()}},mass:{markWeaponsDirty:()=>{}},
   weapons:{executionD:{sam:[],defenseE:{mode:'AUTO'},sovM22D:null}}};
  auto.weapons.executionD.sovM22D={events:[],directors:SOV_D_DIRECTORS.map(sovDDirectorNewD),launchers:SOV_D_LAUNCHERS.map(sovDLauncherNewD),launched:0};
  return auto;
 };
 const makeAsm=(overrides={})=>({trackId:91,trackNumber:901,trackUid:'OBS-91',confirmed:true,sensorDetected:true,sensorAge:.1,
  x:12000,y:0,z:100,vx:-250,vy:0,vz:-2,_kfP:Array(36).fill(0),positionSigmaM:16,altitudeSigmaM:25,velocitySigmaMps:.4,
  sensorSource:'MR710_FREGAT_MA',identity:'UNKNOWN',domain:'AIR',classification:'ASM',classificationConfidence:.8,...overrides});
 const auto=makeAutoShip();auto.combatSystem.trackManager.tracks.set(91,makeAsm());
 const candidate=sovDAutoCandidateD(auto,auto.combatSystem.trackManager.tracks.get(91));
	 simStepCounter=0;sovDAutoDefenceStepD(auto,auto.weapons.executionD.sovM22D);sovDAutoDefenceStepD(auto,auto.weapons.executionD.sovM22D);
	 const sameFrameReleaseCount=auto.weapons.executionD.sovM22D.autoDefenceD.releases;
 simStepCounter=12;sovDAutoDefenceStepD(auto,auto.weapons.executionD.sovM22D);
 simStepCounter=24;sovDAutoDefenceStepD(auto,auto.weapons.executionD.sovM22D);
 const autoState=auto.weapons.executionD.sovM22D.autoDefenceD;
	 out.autoDefence={candidate,sameFrameReleaseCount,pending:auto.weapons.executionD.sovM22D.launchers.filter(q=>q.pending).map(q=>({launcher:q.id,trackId:q.pending.trackId,mode:q.pending.mode,directorId:q.pending.directorId})),
  releases:autoState.releases,lastDecision:autoState.lastDecision,assigned:auto.weapons.executionD.sovM22D.directors.filter(q=>q.assignedTrackId!=null).map(q=>({director:q.id,trackId:q.assignedTrackId,pending:q.pendingLauncherIds.length}))};

 const unauthorized=makeAutoShip('SOV_UNAUTHORIZED');unauthorized.combatSystem.trackManager.tracks.set(91,makeAsm());
 out.unauthorized={auto:sovDQueueLaunchD(unauthorized,{trackId:91,mode:'AUTO',automatic:true}),manualUnknown:sovDQueueLaunchD(unauthorized,{trackId:91,mode:'MANUAL'})};
 const hold=makeAutoShip('SOV_HOLD');hold.weapons.executionD.defenseE.mode='HOLD';hold.combatSystem.trackManager.tracks.set(91,makeAsm());simStepCounter=0;sovDAutoDefenceStepD(hold,hold.weapons.executionD.sovM22D);
 out.modeHold={pending:hold.weapons.executionD.sovM22D.launchers.filter(q=>q.pending).length,decision:hold.weapons.executionD.sovM22D.autoDefenceD.lastDecision};
	 const silent=makeAutoShip('SOV_SILENT');silent.combatSystem.trackManager.tracks.set(91,makeAsm());emconConsumerAllowsB=()=>false;simStepCounter=0;sovDAutoDefenceStepD(silent,silent.weapons.executionD.sovM22D);emconConsumerAllowsB=()=>true;
	 out.sensorSilent={pending:silent.weapons.executionD.sovM22D.launchers.filter(q=>q.pending).length,decision:silent.weapons.executionD.sovM22D.autoDefenceD.lastDecision};
	 const revoked=makeAutoShip('SOV_REVOKED'),revokedTrack=makeAsm();revoked.combatSystem.trackManager.tracks.set(91,revokedTrack);simStepCounter=0;sovDAutoDefenceStepD(revoked,revoked.weapons.executionD.sovM22D);revokedTrack.identity='FRIEND';simStepCounter=1;sovDStepLauncherD(revoked,revoked.weapons.executionD.sovM22D,revoked.weapons.executionD.sovM22D.launchers.find(q=>q.pending),SIM_FIXED_DT);
	 out.preLaunchRevocation={pending:revoked.weapons.executionD.sovM22D.launchers.filter(q=>q.pending).length,reason:revoked.weapons.executionD.sovM22D.launchers[0].holdReason,events:revoked.weapons.executionD.sovM22D.events.map(q=>q.kind)};
	 const expired=makeAutoShip('SOV_EXPIRED');expired.combatSystem.trackManager.tracks.set(91,makeAsm());simStepCounter=0;sovDAutoDefenceStepD(expired,expired.weapons.executionD.sovM22D);const expiringLauncher=expired.weapons.executionD.sovM22D.launchers.find(q=>q.pending);simStepCounter=Math.ceil(SOV_D_AUTO_DEFENCE_POLICY.automaticPendingMaximumS/SIM_FIXED_DT)+1;sovDStepLauncherD(expired,expired.weapons.executionD.sovM22D,expiringLauncher,SIM_FIXED_DT);
	 out.pendingExpiry={pending:expired.weapons.executionD.sovM22D.launchers.filter(q=>q.pending).length,reason:expiringLauncher.holdReason,directors:expired.weapons.executionD.sovM22D.directors.filter(q=>q.assignedTrackId!=null).length};
	 const evaluateVariant=overrides=>{const tr=makeAsm(overrides);auto.combatSystem.trackManager.tracks.set(91,tr);return sovDAutoCandidateD(auto,tr);};
	 out.protection={friend:evaluateVariant({identity:'FRIEND'}),crossing:evaluateVariant({vx:0,vy:250,vz:0}),stale:evaluateVariant({sensorAge:3})};

 const repeat=makeAutoShip('SOV_REPEAT');repeat.combatSystem.trackManager.tracks.set(91,makeAsm());simStepCounter=0;sovDAutoDefenceStepD(repeat,repeat.weapons.executionD.sovM22D);
 out.deterministicFirstCommand=JSON.stringify(out.autoDefence.pending[0])===JSON.stringify(repeat.weapons.executionD.sovM22D.launchers.filter(q=>q.pending).map(q=>({launcher:q.id,trackId:q.pending.trackId,mode:q.pending.mode,directorId:q.pending.directorId}))[0]);

 const manual=makeAutoShip('SOV_MANUAL_REVOKE'),manualTrack=makeAsm({identity:'HOSTILE'});manual.combatSystem.trackManager.tracks.set(91,manualTrack);simStepCounter=0;
 out.manualQueued=sovDQueueLaunchD(manual,{trackId:91,mode:'MANUAL'});manualTrack.identity='FRIEND';simStepCounter=1;const manualLauncher=manual.weapons.executionD.sovM22D.launchers.find(q=>q.pending);sovDStepLauncherD(manual,manual.weapons.executionD.sovM22D,manualLauncher,SIM_FIXED_DT);
 out.manualRevocation={pending:manual.weapons.executionD.sovM22D.launchers.filter(q=>q.pending).length,reason:manualLauncher.holdReason,directors:manual.weapons.executionD.sovM22D.directors.filter(q=>q.assignedTrackId!=null).length};

 const reloadShip=makeAutoShip('SOV_RELOAD_PAUSE'),reloadState=reloadShip.weapons.executionD.sovM22D,reloadLauncher=reloadState.launchers[0];sovDStartReloadD(reloadState,reloadLauncher);const beforePause=reloadLauncher.reloadElapsedS;shipEquipmentOfflineV1=()=>true;sovDStepLauncherD(reloadShip,reloadState,reloadLauncher,1);shipEquipmentOfflineV1=()=>false;const afterPause=reloadLauncher.reloadElapsedS;sovDStepLauncherD(reloadShip,reloadState,reloadLauncher,1);
 const emptyLauncher=sovDLauncherNewD(SOV_D_LAUNCHERS[0]);emptyLauncher.magazineRounds=0;sovDStartReloadD({events:[]},emptyLauncher);
 out.reloadBoundaries={beforePause,afterPause,afterResume:reloadLauncher.reloadElapsedS,pausedReason:reloadLauncher.holdReason,empty:{state:emptyLauncher.state,index:emptyLauncher.reloadPhaseIndex,reason:emptyLauncher.holdReason}};

 const validSave={schema:SOV_D_SAVE_SCHEMA,profileRevision:SOV_D_PROFILE_REVISION,launchers:SOV_D_LAUNCHERS.map(q=>({id:q.id,readyRound:true,magazineRounds:23,reloadPhaseIndex:-1,reloadPhaseElapsedS:0,reloadElapsedS:0,state:'READY'}))};
 const badSave=JSON.parse(JSON.stringify(validSave));badSave.launchers[0]={...badSave.launchers[0],readyRound:false,reloadPhaseIndex:0,reloadPhaseElapsedS:2,reloadElapsedS:2};
 out.saveTimeline={valid:sovDValidateSavedStateD(validSave),bad:sovDValidateSavedStateD(badSave)};

 const alias=makeAutoShip('SOV_ALIAS'),aliasState=alias.weapons.executionD.sovM22D,oldTrack=makeAsm({trackId:101,trackNumber:1001,identity:'HOSTILE'});alias.combatSystem.trackManager.tracks.set(101,oldTrack);aliasState.directors[0].assignedTrackId=101;aliasState.launchers[0].pending={trackId:101,directorId:aliasState.directors[0].id,requestedStep:0,mode:'MANUAL'};aliasState.directors[0].pendingLauncherIds=[aliasState.launchers[0].id];let transferred=0;
 aliasState.commonSamD={trackAliasD:{schema:'AEGIS_ACCEPTED_TRACK_ALIAS_BRIDGE_D_1',maxLostAgeS:6,observedState:tr=>({x:tr.x,y:tr.y,z:tr.z,vx:tr.vx,vy:tr.vy,vz:tr.vz}),covariance:()=>({posSigmaM:20,altSigmaM:25,velSigmaMps:5}),decide:(rows,newId)=>rows.length===1?({ok:true,reason:'UNIQUE_EXISTING_COAST_GATES',pick:rows[0]}):({ok:false,reason:'AMBIGUOUS'}),transferAccepted:()=>{transferred++;return true;}}};
 simStepCounter=0;sovDTrackAliasStepD(alias,aliasState);alias.combatSystem.trackManager.tracks.delete(101);simStepCounter=1;sovDTrackAliasStepD(alias,aliasState);alias.combatSystem.trackManager.tracks.set(202,makeAsm({trackId:202,trackNumber:2002,x:12000-250*SIM_FIXED_DT*2,identity:'HOSTILE'}));simStepCounter=2;sovDTrackAliasStepD(alias,aliasState);
 out.aliasTransfer={transferred,directorTrackId:aliasState.directors[0].assignedTrackId,pendingTrackId:aliasState.launchers[0].pending?.trackId,events:aliasState.events.map(q=>q.kind),truthUsed:aliasState.trackAliasD.truthUsed};
 return out;
})()`;

let result;
try{
  result=vm.runInContext(source+'\n'+testBody,context,{filename:runtimePath,timeout:10000});
}catch(error){
  process.stdout.write(JSON.stringify({schema:'AEGIS_SOV_D_RUNTIME_CONTRACT_GATE_1',status:'FAIL',error:String(error?.stack??error)})+'\n');
  process.exit(1);
}

assert('profileIdentity',result.spec.id==='9M38_URAGAN_EARLY_SIM',result.spec);
assert('publishedDimensions',result.spec.mass===685&&result.spec.length===5.50&&result.spec.clearanceLength===5.55&&result.spec.diameter===.400&&result.spec.span===.860&&result.spec.warhead===70&&result.spec.burn===15,result.spec);
assert('guidanceContract',result.spec.guidance==='PN_ONLY'&&result.spec.midcourse==='PSEUDO_INERTIAL_RADIO_CORRECTION'&&result.spec.terminal==='SARH',result.spec);
assert('twoByTwentyFourInventory',result.independent.initialTotal===48,result.independent);
assert('reloadPhasesSumTwelve',Math.abs(result.reloadDuration-12)<1e-12,result.reloadDuration);
assert('independentReloadProgress',result.independent.a.ready===true&&result.independent.a.magazine===22&&result.independent.b.ready===false&&result.independent.b.magazine===23&&Math.abs(result.independent.b.elapsed-5.75)<1e-12,result.independent);
assert('secondLauncherCompletesAtOwnTwelve',result.secondComplete.ready===true&&result.secondComplete.magazine===22&&result.secondComplete.state==='READY'&&Math.abs(result.secondComplete.elapsed-12)<1e-12,result.secondComplete);
assert('sixMr90Channels',result.channels.count===6&&result.channels.assigned.slice(0,6).every(q=>q.ok)&&result.channels.assigned[6].ok===false&&result.channels.assigned[6].reason==='MR90_TARGET_CHANNELS_EXHAUSTED',result.channels);
assert('observedDtoNoTruthReference',!!result.dto&&result.dto.truthUsed===false&&!/(truthEntity|entityId|actualX|FORBIDDEN)/.test(result.dtoJson),{keys:result.dtoKeys,json:result.dtoJson});
assert('missingMaskFailsClosed',result.maskMissing===false,result.maskMissing);
assert('naturalUnknownInboundAsmEligible',result.autoDefence.candidate?.ok===true&&result.autoDefence.candidate.truthUsed===false,result.autoDefence.candidate);
assert('autoUsesExistingQueueWithTwoRoundCap',result.autoDefence.sameFrameReleaseCount===1&&result.autoDefence.pending.length===2&&result.autoDefence.pending.every(q=>q.trackId===91&&q.mode==='AUTO')&&result.autoDefence.releases===2&&result.autoDefence.assigned.length===1&&result.autoDefence.assigned[0].pending===2&&result.autoDefence.lastDecision.reason==='M22_DEFAULT_SALVO_POLICY_LIMIT',result.autoDefence);
assert('publicAutoAuthorityCannotBeForged',result.unauthorized.auto.reason==='M22_AUTO_AUTHORITY_REQUIRED'&&result.unauthorized.manualUnknown.reason==='IDENTITY_WITHHELD',result.unauthorized);
assert('defenseHoldBlocksAutoRelease',result.modeHold.pending===0&&result.modeHold.decision.reason==='AUTO_OFF',result.modeHold);
assert('searchEmissionGateBlocksAutoRelease',result.sensorSilent.pending===0&&result.sensorSilent.decision.reason==='AIR_SEARCH_EMCON_OR_OFFLINE',result.sensorSilent);
assert('autoAuthorityRecheckedBeforePhysicalLaunch',result.preLaunchRevocation.pending===0&&result.preLaunchRevocation.reason==='PROTECTED_IDENTITY'&&result.preLaunchRevocation.events.includes('M22_AUTO_RELEASE_CANCELLED'),result.preLaunchRevocation);
assert('autoPendingReservationExpires',result.pendingExpiry.pending===0&&result.pendingExpiry.reason==='M22_AUTO_PENDING_EXPIRED'&&result.pendingExpiry.directors===0,result.pendingExpiry);
assert('friendlyCrossingAndStaleWithheld',result.protection.friend.reason==='PROTECTED_IDENTITY'&&result.protection.crossing.reason==='NOT_CLOSING'&&result.protection.stale.reason==='FCS_TRACK_STALE',result.protection);
assert('autoFirstCommandDeterministic',result.deterministicFirstCommand===true,result.deterministicFirstCommand);
assert('manualAuthorityRecheckedBeforePhysicalLaunch',result.manualQueued.ok===true&&result.manualRevocation.pending===0&&result.manualRevocation.reason==='IDENTITY_WITHHELD'&&result.manualRevocation.directors===0,result.manualRevocation);
assert('reloadPausesAndEmptyMagazineDoesNotHoist',result.reloadBoundaries.beforePause===result.reloadBoundaries.afterPause&&result.reloadBoundaries.afterResume>result.reloadBoundaries.afterPause&&result.reloadBoundaries.empty.state==='EMPTY'&&result.reloadBoundaries.empty.index===-1,result.reloadBoundaries);
assert('saveTimelineRejectsSilentClamp',result.saveTimeline.valid.ok===true&&result.saveTimeline.bad.ok===false&&result.saveTimeline.bad.reason==='M22_SAVE_RELOAD_TIMELINE',result.saveTimeline);
assert('acceptedTrackAliasTransfersAtomically',result.aliasTransfer.transferred===1&&result.aliasTransfer.directorTrackId===202&&result.aliasTransfer.pendingTrackId===202&&result.aliasTransfer.events.includes('M22_TRACK_ALIAS_ACCEPTED')&&result.aliasTransfer.truthUsed===false,result.aliasTransfer);

// Text-only architecture assertions complement, but never substitute for, the
// executed state-machine checks above.
const forbidden=['consumeVlsCell','allocateSARH','SPG62_ILLUMINATORS','_vlsInCell','launchType:\'MK41','vlsPhase:true'];
assert('noVlsOrSpgAlias',forbidden.every(token=>!source.includes(token)),forbidden.filter(token=>source.includes(token)));
assert('pnOnlyNotSmLoftClone',source.includes("guidanceLaw:'PN_ONLY'")&&!/SAM_LOFT_B4_PROFILES|KAPPA|computeAPNCorrectionV1|computeZEMCorrectionV1/.test(source),null);
const d4Block=source.slice(source.indexOf('// D4 — narrow'),source.indexOf('function sovDTrackGateD'));
assert('d4NoTruthOrAegisOoda',d4Block.length>0&&!/(truthObjectForTrack|_truthObject|enemyMissiles|targetPool|updateWip118|updateWip119|defenseOoda|navalFlightObjectsD)/.test(d4Block),null);

const pass=Object.values(checks).every(Boolean);
process.stdout.write(JSON.stringify({schema:'AEGIS_SOV_D_RUNTIME_CONTRACT_GATE_1',status:pass?'PASS':'FAIL',pass,checks,details},null,2)+'\n');
process.exit(pass?0:1);

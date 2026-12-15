// SOV_D — early Project 956 M-22 Uragan / 9M38 integration.
//
// Authority contract:
//   * fixed-step simulation owns launcher, director, inventory and assignments;
//   * mid-course correction is copied only from the owning ship's measured EKF
//     track (never from a truth entity or hidden target position);
//   * the common SAM core owns flight, navigation, SARH receiver, fuze and damage;
//   * the renderer receives immutable scalar snapshots and never feeds a pose
//     back into clearance, guidance or fire-control decisions.
//
// This source is injected after SOV_C.  SOV_C remains the AK-630/MR-123 owner
// and advances executionD.ticks; sovDStepD() deliberately does not advance it.
const SOV_D_SCHEMA='AEGIS_SOV_D_M22_9M38_1';
const SOV_D_SAVE_SCHEMA='AEGIS_SOV_D_M22_MAGAZINE_1';
const SOV_D_RENDER_SCHEMA='AEGIS_SOV_D_M22_RENDER_1';
const SOV_D_PROFILE_REVISION='SOV_D_M22_9M38_1';

const SOV_D_9M38_SPEC=Object.freeze({
 id:'9M38_URAGAN_EARLY_SIM',weaponKey:'M22_9M38',launcherSystem:'M-22 URAGAN',
 // The early-round table directly supports mass/performance, while the public
 // 5.50/0.40/0.86 m drawing is a later 9M38M1 family analog. Physics uses that
 // explicit family analog; conservative deck clearance uses the supplied
 // model's measured 5.55 m upper bound. The values are not silently averaged.
 launchMassKg:685,lengthM:5.50,clearanceLengthM:5.55,bodyDiameterM:.400,
 controlSpanM:.860,wingSpanM:.702,warheadMassKg:70,
 motorType:'SINGLE_CHAMBER_DUAL_MODE_SOLID',publicBurnTimeS:15,
 publicSpeedRangeMps:Object.freeze([850,1000]),publicMaxManeuverG:19,
 publicRangeKm:Object.freeze({minimum:3.5,nominal:25,conditionalMaximum:30,lowAltitudeReference:12}),
 publicAltitudeM:Object.freeze({minimum:25,maximumRange:Object.freeze([18000,20000])}),
 // ANALOG_9M38M1 timing is a scheduling reference, not asserted early-9M38
 // hardware data.  Capture remains RF/SNR/gimbal driven in the common core.
 radioCorrectionBeginS:3,captureConfirmationS:.6,
 guidanceLaw:'PN_ONLY',midcourse:'PSEUDO_INERTIAL_RADIO_CORRECTION',terminal:'SARH',
 seekerType:'SARH',profileId:'9M38_URAGAN_EARLY_SIM',navProfileId:'M22_9M38_INS_D',
 maxLifeS:65,defaultSalvoPerTarget:2,workingSupportedMissiles:12,
 provenance:Object.freeze({
  massWarheadLowSpeedRangeAltitude:'PUBLIC_TECHNICAL_EARLY_9M38',
  highSpeedAndManeuverAnchor:'PUBLIC_SECONDARY_TECHNICAL_RANGE',
  lengthDiameterControlSpan:'ANALOG_9M38M1_FAMILY_GEOMETRY',
  motorDualModeArchitecture:'PUBLIC_TECHNICAL_EARLY_9M38',
  singleChamberAndBurnTime:'ANALOG_9M38M1+PUBLIC_SECONDARY_TECHNICAL',
  launcherInventoryCadence:'CORPORATE_HISTORY_KAZAN_EDB_SOYUZ',
  radioCorrectionAndTerminalSarh:'PUBLIC_SECONDARY_NAVAL',
  correctionVectorAndTiming:'ANALOG_9M38M1_NOT_EARLY_EQUIPMENT_SPEC',
  wingSpan:'ANALOG_9M38M1',
  thrustCurveAerodynamicsServoRfThresholds:'SIM_TUNED_NOT_REAL_EQUIPMENT_SPEC'
 }),
 citations:Object.freeze([
  'https://kai.ru/documents/10181/9639868/%E2%84%964%D0%91%D1%83%D0%BA%D0%BB%D0%B5%D1%82%2B%D0%9E%D0%9A%D0%91%2B%D0%A1%D0%9E%D0%AE%D0%97.pdf/e6b505e1-8d44-4c60-b076-9e82f08f900a',
  'https://makware.ru/download/ZRK_BUK_raketa_9M38M1.pdf',
  'https://epizodyspace.ru/bibl/vasilin/zenitnye/vasilin-zenitnye-2001.pdf',
  'http://pvo.guns.ru/naval/m22.htm'
 ])
});

const SOV_D_LAUNCHER_SPEC=Object.freeze({
 schema:'AEGIS_MS196_3S90_LAUNCHER_D_1',launcherCount:2,roundsPerLauncher:24,
 cadenceS:12,minimumElevationDeg:5,maximumElevationDeg:82,
 yawRateDegS:35,pitchRateDegS:24,yawAccelDegS2:70,pitchAccelDegS2:48,
 aimToleranceDeg:.35,settleS:.22,clearanceRadiusM:.430,pendingMaximumS:30,
 // The named phases are functional animation states.  Only their 12 s sum is
 // tied to the published launcher cadence; the split is SIM_TUNED.
 reloadPhases:Object.freeze([
  Object.freeze({id:'RAIL_CLEAR',durationS:.8}),
  Object.freeze({id:'ARM_RETURN',durationS:2.2}),
  Object.freeze({id:'DRUM_INDEX',durationS:2.3}),
  Object.freeze({id:'HOIST_TRANSFER',durationS:3.7}),
  Object.freeze({id:'RAIL_LOAD',durationS:3.0})
 ]),
 provenance:Object.freeze({countInventoryCadence:'CORPORATE_HISTORY_KAZAN_EDB_SOYUZ',mechanicalLimitsServoPhaseSplitAndPendingTimeout:'SIM_TUNED_NOT_REAL_EQUIPMENT_SPEC'})
});

const SOV_D_MR90_SPEC=Object.freeze({
 schema:'AEGIS_MR90_3R90_OREKH_D_1',targetChannels:6,defaultMissilesPerTarget:2,
 workingTotalSupportedMissiles:12,yawRateDegS:48,pitchRateDegS:36,
 yawAccelDegS2:96,pitchAccelDegS2:72,beamHalfAngleDeg:1.5,
 settleS:.25,trackMaximumAgeS:2,minimumHealth01:.08,
 // The documentary NATO band label is H/I.  The common ESM schema uses the
 // project's normalized IJ bucket for this frequency; neither value is a
 // claim about exact early-production RF parameters.
 band:'IJ',documentaryBand:'H/I',frequencyMHz:9500,esmCompatibilityPower:420,
 provenance:Object.freeze({sixDirectorsSixTargets:'PUBLISHED_PROJECT956_PLUS_CONSISTENT_SECONDARY',twoMissilesPerTargetAndTwelveSupported:'SECONDARY_WORKING_NOT_HARD_PHYSICAL_LIMIT',documentaryBand:'SECONDARY_WORKING_NOT_PRIMARY_RF_SPEC',servoBeamRf:'SIM_TUNED_NOT_REAL_EQUIPMENT_SPEC'})
});

const SOV_D_LAUNCHERS=Object.freeze([
 Object.freeze({id:'MS196_FORE',nodeId:'shtilf',moduleName:'MS-196 함수 M-22 발사기',maskId:'shtilf',
  pivotM:Object.freeze({x:35.11493,y:0,z:12.78931}),phaseCentreM:Object.freeze({x:34.96293,y:0,z:14.01931}),
  restAzRad:0,restElRad:0,restDirection:1}),
 Object.freeze({id:'MS196_AFT',nodeId:'shtila',moduleName:'MS-196 함미 M-22 발사기',maskId:'shtila',
  pivotM:Object.freeze({x:-43.94124,y:0,z:9.57157}),phaseCentreM:Object.freeze({x:-43.79224,y:0,z:10.80157}),
  restAzRad:Math.PI,restElRad:0,restDirection:-1})
]);

const SOV_D_DIRECTORS=Object.freeze([
 Object.freeze({id:'MR90_1',equipmentId:'MR_90_OREKH_1',nodeId:'orekh1',moduleName:'3R90 Orekh / OP-3 1',maskId:'orekh1',restAzRad:0,pivotM:Object.freeze({x:2.825036,y:-7.307398,z:9.022895})}),
 Object.freeze({id:'MR90_2',equipmentId:'MR_90_OREKH_2',nodeId:'orekh2',moduleName:'3R90 Orekh / OP-3 2',maskId:'orekh2',restAzRad:0,pivotM:Object.freeze({x:2.825036,y:7.319505,z:9.022895})}),
 Object.freeze({id:'MR90_3',equipmentId:'MR_90_OREKH_3',nodeId:'orekh3',moduleName:'3R90 Orekh / OP-3 3',maskId:'orekh3',restAzRad:0,pivotM:Object.freeze({x:7.457415,y:-6.850950,z:10.963873})}),
 Object.freeze({id:'MR90_4',equipmentId:'MR_90_OREKH_4',nodeId:'orekh4',moduleName:'3R90 Orekh / OP-3 4',maskId:'orekh4',restAzRad:0,pivotM:Object.freeze({x:7.390150,y:6.898265,z:11.232587})}),
 Object.freeze({id:'MR90_5',equipmentId:'MR_90_OREKH_5',nodeId:'orekh5',moduleName:'3R90 Orekh / OP-3 5',maskId:'orekh5',restAzRad:Math.PI,pivotM:Object.freeze({x:-19.268413,y:-4.221131,z:14.233563})}),
 Object.freeze({id:'MR90_6',equipmentId:'MR_90_OREKH_6',nodeId:'orekh6',moduleName:'3R90 Orekh / OP-3 6',maskId:'orekh6',restAzRad:Math.PI,pivotM:Object.freeze({x:-19.268413,y:4.221126,z:14.233563})})
]);

// Builder replaces this token with the deterministic offline BVH artifact.
// Missing or malformed data remains fail-closed; no runtime mesh raycast is
// permitted as a fallback.
const SOV_D_RUNTIME_MASK=Object.freeze(typeof __SOV_D_RUNTIME_MASK_JSON__==='undefined'?{
 schema:'SOV_D_M22_OCCLUSION_MASK_MISSING',grid:{azimuth:{count:360,stepDeg:1},elevation:{count:111,minDeg:-20,stepDeg:1}},sources:{},valid:false
}:__SOV_D_RUNTIME_MASK_JSON__);
const SOV_D_MASK_BYTES=new Map();

function sovDDegD(x){return x*Math.PI/180;}
function sovDEventD(s,kind,data={}){const row={step:simStepCounter,kind,...data,truthUsed:false};s.events.push(row);if(s.events.length>256)s.events.shift();return row;}
function sovDDecodeMaskD(id){
 if(SOV_D_MASK_BYTES.has(id))return SOV_D_MASK_BYTES.get(id);const q=SOV_D_RUNTIME_MASK.sources?.[id];
 if(!q||typeof q.dataBase64!=='string')return null;
 try{const raw=atob(q.dataBase64),a=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)a[i]=raw.charCodeAt(i);SOV_D_MASK_BYTES.set(id,a);return a;}catch(_){return null;}
}
function sovDMaskBlockedCellD(id,azIndex,elIndex){
 const q=SOV_D_RUNTIME_MASK.sources?.[id],a=sovDDecodeMaskD(id),azCount=Number(SOV_D_RUNTIME_MASK.grid?.azimuth?.count)||360,elCount=Number(SOV_D_RUNTIME_MASK.grid?.elevation?.count)||111;
 if(!q||!a||elIndex<0||elIndex>=elCount)return true;azIndex=((azIndex%azCount)+azCount)%azCount;
 const bit=elIndex*azCount+azIndex,byte=a[bit>>3];return byte==null||((byte>>(bit&7))&1)!==0;
}
function sovDMaskClearD(id,bodyAzRad,bodyElRad){
 if(!Number.isFinite(bodyAzRad)||!Number.isFinite(bodyElRad))return false;
 const g=SOV_D_RUNTIME_MASK.grid??{},azStep=Number(g.azimuth?.stepDeg)||1,elStep=Number(g.elevation?.stepDeg)||1,elMin=Number(g.elevation?.minDeg??-20),az=(bodyAzRad*180/Math.PI%360+360)%360,el=bodyElRad*180/Math.PI,af=az/azStep,ef=(el-elMin)/elStep,a0=Math.floor(af),a1=a0+1,e0=Math.floor(ef),e1=e0+1;
 return !sovDMaskBlockedCellD(id,a0,e0)&&!sovDMaskBlockedCellD(id,a1,e0)&&!sovDMaskBlockedCellD(id,a0,e1)&&!sovDMaskBlockedCellD(id,a1,e1);
}
function sovDStepAxisD(value,rate,target,maxRate,accel,dt,angular=true){
 const err=angular?angNorm(target-value):target-value,want=clamp(err*4,-maxRate,maxRate);rate+=clamp(want-rate,-accel*dt,accel*dt);
 let next=value+rate*dt;if((angular?angNorm(target-next):target-next)*err<0){next=target;rate=0;}
 return {value:angular?angNorm(next):next,rate,error:angular?Math.abs(angNorm(target-next)):Math.abs(target-next)};
}
function sovDPointStateD(r,p){return typeof ownerPointStateD==='function'?ownerPointStateD(r,p):sovCPointStateC(r,p);}
function sovDBodyAnglesD(r,originM,targetM){return sovCBodyAnglesC(r,{x:originM.xM??originM.x,y:originM.yM??originM.y,z:originM.zM??originM.z},targetM);}
function sovDMeasuredTrackD(r,trackId){return r?.combatSystem?.trackManager?.tracks?.get(Number(trackId))??null;}
function sovDTrackStateD(r,trackId,maxAgeS=SOV_D_MR90_SPEC.trackMaximumAgeS){
 const tr=sovDMeasuredTrackD(r,trackId);if(!tr||!tr.confirmed||tr.sensorDetected===false||!Number.isFinite(tr.sensorAge)||tr.sensorAge>maxAgeS)return null;
 const k=typeof trackCovarianceMetrics==='function'?trackCovarianceMetrics(tr):{posSigmaM:Number(tr.measurementSigmaM)||999,altSigmaM:Number(tr.altitudeSigmaM)||999,velSigmaMps:Number(tr.velocitySigmaMps)||999};
 const nowS=simStepCounter*SIM_FIXED_DT,lastObservationAtS=nowS-Math.max(0,Number(tr.sensorAge)||0),P=tr._kfP?Array.from(tr._kfP):null;
 // tr.x/_kfX is already propagated to the current fixed tick. Keep its state
 // epoch separate from the last observation epoch to prevent double prediction.
 // This DTO contains the operator-visible track number, not a physical entity
 // id.  No truth object/reference is copied across this boundary.
 return {schema:'AEGIS_M22_MEASURED_TRACK_D_1',trackId:Number(tr.trackId),trackNumber:Number(tr.trackNumber??tr.trackId),
  positionM:{x:worldToMeters(tr.x),y:worldToMeters(tr.y),z:Number(tr.z)||0},
  velocityMps:{x:worldSpeedToMps(tr.vx??0),y:worldSpeedToMps(tr.vy??0),z:Number(tr.vz)||0},
  covariance6x6:P,positionSigmaM:k.posSigmaM,altitudeSigmaM:k.altSigmaM,velocitySigmaMps:k.velSigmaMps,
  stateAtS:nowS,measuredAtS:nowS,lastObservationAtS,sensorAgeS:Number(tr.sensorAge)||0,
  fireControlQuality:clamp(Number(tr.fireControlQuality??tr.trackQuality??0),0,1),
  trackQuality:clamp(Number(tr.trackQuality??tr.fireControlQuality??0),0,1),
  kinematicQuality:clamp(Number(tr.kinematicQuality??tr.trackQuality??0),0,1),
  source:String(tr.sensorSource??'OBSERVED_TRACK'),classification:String(tr.classification??tr.domain??'AIR'),
  identity:normalizeTrackOperatorIdentityA3(tr._operatorIdentity??tr.identity),domain:String(tr.domain??'AIR'),truthUsed:false};
}
function sovDPredictTrackD(q,nowS=simStepCounter*SIM_FIXED_DT){
 if(!q)return null;const age=Math.max(0,nowS-(Number.isFinite(q.stateAtS)?q.stateAtS:q.measuredAtS));
 return {...q,positionM:{x:q.positionM.x+q.velocityMps.x*age,y:q.positionM.y+q.velocityMps.y*age,z:q.positionM.z+q.velocityMps.z*age},predictionAgeS:age,truthUsed:false};
}

function sovDEmitterRegistryD(base){
 const reject=new Set(SOV_D_DIRECTORS.map(q=>q.equipmentId)),entries=(base?.entries??[]).filter(q=>!reject.has(q.id));
 for(const [index,d] of SOV_D_DIRECTORS.entries())entries.push({id:d.equipmentId,order:240+index,category:'FIRE_CONTROL',outputKind:'RADAR',physicalEmission:true,installed:true,active:true,enabledKey:d.id,sensorKey:'mr90',runtimeEmissionKey:d.id,hardpointKey:'mr90_'+(index+1),mountKind:'PROFILE_HARDPOINT',bandMode:'FIXED',band:SOV_D_MR90_SPEC.band,documentaryBand:SOV_D_MR90_SPEC.documentaryBand,frequencyMHz:SOV_D_MR90_SPEC.frequencyMHz,power:SOV_D_MR90_SPEC.esmCompatibilityPower,powerProvenance:'SIM_TUNED_LEGACY_GAME_COMPATIBILITY_UNIT_NOT_WATTS_OR_ERP',family:'3R90 OREKH / OP-3 / FRONT DOME',emitterClass:'FIRE_CONTROL_RADAR',rotorKey:d.id,beamwidthDeg:SOV_D_MR90_SPEC.beamHalfAngleDeg*2,beamwidthProvenance:'SIM_TUNED_NOT_REAL_EQUIPMENT_SPEC',rpmField:'rpm',double:false,system:'3R90 Orekh / OP-3 illumination station',nato:'Front Dome',role:'M22_FIRE_CONTROL_RESOURCE_AND_SARH_ILLUMINATION',hardpointM:{...d.pivotM},confidence:'MODEL_DERIVED_PHASE_CENTRE__RF_PARAMETERS_SIM_TUNED',provenance:'MODEL_REGISTRATION_VIEWER_V9_1_PLUS_PUBLIC_SYSTEM_ARCHITECTURE__MR90_INTERNAL_ID_LEGACY_ONLY'});
 return {...base,registryId:'SOV956_EARLY_MR710_MR123_MR90_EMITTERS_D',entries,provenance:'SOV_D_MR710_SEARCH__TWO_MR123_CIWS_DIRECTORS__SIX_MR90_M22_DIRECTORS'};
}
function sovDProfilePatchD(p,R){
 p.revision=SOV_D_PROFILE_REVISION;p.capabilities={...p.capabilities,weapons:true,closeInDefenseOnly:false,m22AirDefense:true};const hp=p.geometry.hardpoints;
 hp.m22Launchers=SOV_D_LAUNCHERS.map(q=>({id:q.id,name:q.moduleName,...q.pivotM,installed:true,basis:'MODEL_REGISTRATION_VIEWER_V9_1'}));
 hp.mr90=SOV_D_DIRECTORS.map((q,i)=>({id:q.id,name:q.moduleName,...q.pivotM,installed:true,basis:'MODEL_DERIVED_PHASE_CENTRE_PROXY',hardpointKey:'mr90_'+(i+1)}));
 for(const [i,q] of SOV_D_DIRECTORS.entries())hp['mr90_'+(i+1)]={id:q.id,name:q.moduleName,...q.pivotM,hL:.85,hW:.85,hH:1.1,installed:true,basis:'MODEL_DERIVED_PHASE_CENTRE_PROXY'};
 p.sensors={...p.sensors,installed:[...new Set([...(p.sensors.installed??[]),...SOV_D_DIRECTORS.map(q=>q.equipmentId)])],mr90:{...SOV_D_MR90_SPEC,rpm:0}};
 p.equipment={...p.equipment,registryId:'SOV_EARLY_MR710_MR123_MR90_M22_D',illuminators:SOV_D_DIRECTORS.map((q,i)=>({id:q.equipmentId,moduleId:'MR90_3R90_OREKH_D',moduleName:q.moduleName,hardpointId:'mr90_'+(i+1),providerId:q.id,role:'M22_FIRE_CONTROL_RESOURCE_AND_SARH_ILLUMINATION'})),emitters:sovDEmitterRegistryD(p.equipment.emitters)};
 p.weapons={...p.weapons,m22:{schema:'AEGIS_M22_3S90_WEAPON_D_1',profileId:SOV_D_9M38_SPEC.profileId,inventoryTotal:48,inventoryStateProvenance:'DERIVED_TOTAL_PRESERVING_STATE_MODEL',launchers:SOV_D_LAUNCHERS.map(q=>({id:q.id,rounds:24,readyRound:1,magazineRounds:23,cadenceS:SOV_D_LAUNCHER_SPEC.cadenceS})),directors:SOV_D_DIRECTORS.map(q=>q.id),targetChannels:SOV_D_MR90_SPEC.targetChannels}};
 // SOV_A's calibrated lightship parcel included every weapon implicitly.  D
 // exposes 48 rounds as dynamic mass, so remove their full-load mass and first
 // moment from the effective lightship rather than adding 32.88 t twice.
 const m22Rows=SOV_D_LAUNCHERS.map(l=>({massKg:SOV_D_LAUNCHER_SPEC.roundsPerLauncher*SOV_D_9M38_SPEC.launchMassKg,p:{x:l.pivotM.x,y:l.pivotM.y,z:l.pivotM.z-2}})),m22MassKg=m22Rows.reduce((n,q)=>n+q.massKg,0),oldLightshipKg=p.mass.lightshipKg,oldLightshipCG={...p.mass.targetLightshipCGM},m22Moment=m22Rows.reduce((m,q)=>({x:m.x+q.massKg*q.p.x,y:m.y+q.massKg*q.p.y,z:m.z+q.massKg*q.p.z}),{x:0,y:0,z:0}),lightshipKg=oldLightshipKg-m22MassKg;
 if(!(lightshipKg>0))throw Error('SOV_D_M22_MASS_CLOSURE_INVALID');
 p.mass={...p.mass,lightshipKg,targetLightshipCGM:{x:(oldLightshipKg*oldLightshipCG.x-m22Moment.x)/lightshipKg,y:(oldLightshipKg*oldLightshipCG.y-m22Moment.y)/lightshipKg,z:(oldLightshipKg*oldLightshipCG.z-m22Moment.z)/lightshipKg},provenance:String(p.mass.provenance).replace('no weapons or aircraft mass','M-22 rounds separated as dynamic mass; no aircraft mass')};
 p.renderer={...p.renderer,builderId:'SOV_VIEWER9_1_THREE_D_M22_9M38'};p.parity={baselineId:'SOV_C',expectedBehavior:'EXISTING_SHIPS_UNCHANGED__SOV_NPC_AK630_PLUS_M22_AIR_DEFENCE'};
 p.provenance={...p.provenance,tuned:[...(p.provenance.tuned??[]),'M-22 launcher servo/reload phase split','3R90/OP-3 servo/RF/capture thresholds','early 9M38 thrust/aerodynamics']};return p;
}
function sovDDamageBoxesD(){return [...SOV_D_LAUNCHERS.map(q=>({name:q.moduleName,oX:q.pivotM.x,oY:q.pivotM.y,hL:2.8,hW:1.7,zMin:q.pivotM.z-1,zMax:q.pivotM.z+2.2,system:q.id,targetId:'SOV_'+q.id})),...SOV_D_DIRECTORS.map(q=>({name:q.moduleName,oX:q.pivotM.x,oY:q.pivotM.y,hL:.85,hW:.85,zMin:q.pivotM.z-1,zMax:q.pivotM.z+1.25,system:q.id,targetId:'SOV_'+q.id}))];}

function sovDLauncherNewD(q){return {...q,bodyYawRad:q.restAzRad,elevationRad:q.restElRad,yawRateRadS:0,pitchRateRadS:0,state:'READY',readyRound:true,magazineRounds:SOV_D_LAUNCHER_SPEC.roundsPerLauncher-1,reloadPhaseIndex:-1,reloadPhaseElapsedS:0,reloadElapsedS:0,settleRemainingS:0,pending:null,holdReason:null,fireSerial:0,lastLaunchStep:null};}
function sovDDirectorNewD(q){return {...q,bodyYawRad:q.restAzRad,elevationRad:0,yawRateRadS:0,pitchRateRadS:0,settleRemainingS:0,assignedTrackId:null,pendingLauncherIds:[],supportedMissileIds:[],emissionActive:false,aligned:false,holdReason:'UNASSIGNED'};}
function sovDRuntimeEmitterMapD(r){const cs=r.combatSystem??(r.combatSystem={}),fc=cs.fireControl??(cs.fireControl={});return fc.runtimeEmitterStates??(fc.runtimeEmitterStates=new Map());}
function sovDPublishEmitterStateD(r,d){sovDRuntimeEmitterMapD(r).set(String(d.id),Object.freeze({equipmentId:d.equipmentId,emissionActive:!!d.emissionActive,step:simStepCounter,ownerEntityId:r.entityId}));}
function sovDNewStateD(r,e,commonSamD){
 const o=observerC(r);for(const q of SOV_D_DIRECTORS){o.enabled[q.id]=true;o.rotors[q.id]=q.restAzRad;}
 const s={schema:SOV_D_SCHEMA,ownerEntityId:r.entityId,profileRevision:r.context.profile.revision,ticks:0,events:[],launchers:SOV_D_LAUNCHERS.map(sovDLauncherNewD),directors:SOV_D_DIRECTORS.map(sovDDirectorNewD),launched:0,terminalResults:[],truthFieldsExposed:false,pendingRestore:null,
  // TRANSIENT_FUNCTION_PROVIDER: lexical createWeaponContextD owns the common
  // SAM implementation.  This reference is never exported or saved.
  commonSamD};e.sovM22D=s;for(const d of s.directors)sovDPublishEmitterStateD(r,d);return s;
}
function sovDHasActiveM22D(r){return !!r&&sovHullA(r)&&resolveShipProfile(r.profileId)?.revision===SOV_D_PROFILE_REVISION&&r.weapons?.executionD?.sovM22D!=null;}
function sovDStateD(r){return r?.weapons?.executionD?.sovM22D??null;}
function sovDLauncherOperationalD(r,l){const damage=Math.max(r.flooding.readDamage(l.moduleName),shipSystemDamageB(r,l.id)),power=!shipEquipmentOfflineV1(r)&&shipSystemDamageB(r,'CDC')<95;return {ok:power&&damage<92,damage,reason:!power?'POWER_OR_CDC':damage>=92?'DAMAGE':null};}
function sovDDirectorOperationalD(r,d){
 const decision=emconEquipmentDecisionB(r,d.equipmentId),health=observerHealthC(r,d.moduleName),damage=Math.max(r.flooding.readDamage(d.moduleName),shipSystemDamageB(r,d.id));
 return {allowed:decision.allowed&&health>SOV_D_MR90_SPEC.minimumHealth01&&damage<92,emissionActive:decision.emissionActive&&health>SOV_D_MR90_SPEC.minimumHealth01&&damage<92,health,damage,reason:!decision.allowed?decision.reason:health<=SOV_D_MR90_SPEC.minimumHealth01||damage>=92?'DAMAGE':null,decision};
}
function sovDDirectorForTrackD(s,trackId){return s.directors.find(q=>q.assignedTrackId===Number(trackId))??null;}
function sovDLiveMissilesForDirectorD(r,d){const rows=r.weapons.executionD.sam;return rows.filter(m=>m?._m22DirectorIdD===d.id&&!m.dead&&m.alive!==false);}
function sovDCleanupAssignmentsD(r,s){
 for(const d of s.directors){d.supportedMissileIds=sovDLiveMissilesForDirectorD(r,d).map(m=>m.id);d.pendingLauncherIds=s.launchers.filter(l=>l.pending?.directorId===d.id).map(l=>l.id);if(!d.supportedMissileIds.length&&!d.pendingLauncherIds.length){d.assignedTrackId=null;d.emissionActive=false;d.aligned=false;d.holdReason='UNASSIGNED';}}
}
// TRACK-C remains the sole alias authority. This transient adapter remembers
// only owner-observed SI kinematics/covariance and asks the lexical common
// bridge to approve and transfer a unique reacquisition. It is never saved.
function sovDAliasStateD(s){return s.trackAliasD??(s.trackAliasD={schema:'AEGIS_SOV_D_TRACK_ALIAS_TRANSIENT_1',previousFirmIds:new Set(),lastFirm:new Map(),lost:new Map(),events:[],truthUsed:false});}
function sovDAliasDomainD(tr){const d=String(tr?.domain??tr?.classification??'UNKNOWN').toUpperCase();return d==='ASM'||d==='MISSILE'?'MISSILE':d==='AIR'?'AIR':'OTHER';}
function sovDAliasFirmD(tr){return !!tr&&tr.confirmed===true&&tr.sensorDetected!==false&&!tr.memActive&&!tr.reacquiring;}
function sovDAliasReferencedIdsD(r,s){const out=new Set();for(const d of s.directors)if(Number.isInteger(d.assignedTrackId))out.add(d.assignedTrackId);for(const l of s.launchers)if(Number.isInteger(l.pending?.trackId))out.add(l.pending.trackId);for(const m of r.weapons.executionD.sam)if(m?._m22OwnerRuntimeD===r&&!m.dead&&m.alive!==false&&Number.isInteger(m.assignedTargetId))out.add(m.assignedTargetId);return out;}
function sovDAliasRecordD(a,row){a.events.push({...row,step:simStepCounter,truthUsed:false});if(a.events.length>64)a.events.shift();}
function sovDAliasCanTransferD(s,oldId,newId){return s.directors.filter(d=>d.assignedTrackId===oldId).length<=1&&s.directors.every(d=>d.assignedTrackId!==newId);}
function sovDTransferTrackAliasD(s,oldId,newId,reason){if(!sovDAliasCanTransferD(s,oldId,newId))return false;for(const d of s.directors)if(d.assignedTrackId===oldId)d.assignedTrackId=newId;for(const l of s.launchers)if(l.pending?.trackId===oldId)l.pending={...l.pending,trackId:newId};sovDEventD(s,'M22_TRACK_ALIAS_ACCEPTED',{oldTrackId:oldId,newTrackId:newId,reason});return true;}
function sovDTrackAliasStepD(r,s){
 const bridge=s.commonSamD?.trackAliasD;if(!bridge||bridge.schema!=='AEGIS_ACCEPTED_TRACK_ALIAS_BRIDGE_D_1')return;const a=sovDAliasStateD(s),tracks=r?.combatSystem?.trackManager?.tracks;if(!(tracks instanceof Map))return;
 const currentFirm=new Map();for(const [id,tr] of tracks)if(Number.isInteger(Number(id))&&sovDAliasFirmD(tr))currentFirm.set(Number(id),tr);const refs=sovDAliasReferencedIdsD(r,s);
 for(const [id,tr] of currentFirm){const st=bridge.observedState(tr),cov=bridge.covariance(tr);if(!st||![st.x,st.y,st.z,st.vx,st.vy,st.vz,cov?.posSigmaM,cov?.velSigmaMps].every(Number.isFinite))continue;a.lastFirm.set(id,{state:{...st},cov:{posSigmaM:cov.posSigmaM,altSigmaM:cov.altSigmaM,velSigmaMps:cov.velSigmaMps},domain:sovDAliasDomainD(tr),step:simStepCounter});}
 for(const oldId of refs){if(currentFirm.has(oldId)){a.lost.delete(oldId);continue;}const last=a.lastFirm.get(oldId);if(last&&!a.lost.has(oldId))a.lost.set(oldId,{oldId,lostStep:simStepCounter,last});}
 const newFirm=[...currentFirm].filter(([id])=>!a.previousFirmIds.has(id)).sort((x,y)=>x[0]-y[0]);
 for(const [newId,tr] of newFirm){
  if(a.lost.has(newId)){a.lost.delete(newId);continue;}const nowS=simStepCounter*SIM_FIXED_DT,candidates=[];
  for(const [oldId,lost] of [...a.lost].sort((x,y)=>x[0]-y[0])){const ageS=Math.max(0,nowS-lost.lostStep*SIM_FIXED_DT);if(ageS>bridge.maxLostAgeS+1e-9||lost.last.domain!==sovDAliasDomainD(tr))continue;const ns=bridge.observedState(tr),os=lost.last.state;if(!ns)continue;const coast={x:os.x+os.vx*ageS,y:os.y+os.vy*ageS,z:Math.max(0,os.z+os.vz*ageS),vx:os.vx,vy:os.vy,vz:os.vz},cov=lost.last.cov,dp=Math.hypot(ns.x-coast.x,ns.y-coast.y,ns.z-coast.z),dv=Math.hypot(ns.vx-coast.vx,ns.vy-coast.vy,ns.vz-coast.vz),posGate=Math.max(600,3*cov.posSigmaM),velGate=Math.max(120,3*cov.velSigmaMps);if(dp<=posGate&&dv<=velGate)candidates.push({oldId,newId,score:dp/posGate+dv/velGate,dp,dv,posGate,velGate,coast});}
  const decision=bridge.decide(candidates,newId,tr);if(!decision?.ok){if(candidates.length)sovDAliasRecordD(a,{event:'ALIAS_REJECTED',newTrackId:newId,reason:decision?.reason??'NO_DECISION',candidateCount:candidates.length});continue;}
  const oldId=Number(decision.pick?.oldId);if(!Number.isInteger(oldId)||!sovDAliasCanTransferD(s,oldId,newId)){sovDAliasRecordD(a,{event:'ALIAS_REJECTED',oldTrackId:oldId,newTrackId:newId,reason:'M22_CHANNEL_CONFLICT',candidateCount:candidates.length});continue;}
  if(bridge.transferAccepted(oldId,newId)!==true){sovDAliasRecordD(a,{event:'ALIAS_REJECTED',oldTrackId:oldId,newTrackId:newId,reason:'COMMON_TRANSFER_REJECTED',candidateCount:candidates.length});continue;}if(!sovDTransferTrackAliasD(s,oldId,newId,decision.reason))throw Error('SOV_D_ALIAS_NONATOMIC_AFTER_COMMON_TRANSFER');
  a.lost.delete(oldId);a.lastFirm.delete(oldId);sovDAliasRecordD(a,{event:'ALIAS_ACCEPTED',oldTrackId:oldId,newTrackId:newId,reason:decision.reason,candidateCount:candidates.length});
 }
 for(const [oldId,lost] of a.lost)if((simStepCounter-lost.lostStep)*SIM_FIXED_DT>bridge.maxLostAgeS+1e-9||!refs.has(oldId))a.lost.delete(oldId);for(const id of a.lastFirm.keys())if(!currentFirm.has(id)&&!refs.has(id)&&!a.lost.has(id))a.lastFirm.delete(id);a.previousFirmIds=new Set(currentFirm.keys());
}
function sovDDirectorAimD(r,d,q){const p=sovDPredictTrackD(q),origin=sovDPointStateD(r,d.pivotM),a=sovDBodyAnglesD(r,origin,p.positionM);return {...a,clear:sovDMaskClearD(d.maskId,a.az,a.el),predicted:p};}
function sovDAssignDirectorD(r,s,trackId,track=null){
 const id=Number(trackId),shared=sovDDirectorForTrackD(s,id);if(shared){
  const committed=shared.supportedMissileIds.length+shared.pendingLauncherIds.length;if(committed>=SOV_D_MR90_SPEC.defaultMissilesPerTarget)return {ok:false,reason:'M22_DEFAULT_SALVO_POLICY_LIMIT'};
  const op=sovDDirectorOperationalD(r,shared),q=track??sovDTrackStateD(r,id),aim=q?sovDDirectorAimD(r,shared,q):null;
  // Do not bind a second round to a damaged, silenced, stale or geometrically
  // masked channel merely because it already owns the track.
  if(!op.allowed)return {ok:false,reason:op.reason??'MR90_UNAVAILABLE'};
  if(!aim?.clear)return {ok:false,reason:q?'MR90_ILLUMINATION_GEOMETRY_BLOCKED':'FCS_TRACK_STALE'};
  return {ok:true,director:shared,shared:true};
 }
 const q=track??sovDTrackStateD(r,id),rows=[];let operationalFree=0;
 for(const d of s.directors){if(d.assignedTrackId!=null)continue;const op=sovDDirectorOperationalD(r,d);if(!op.allowed)continue;operationalFree++;const aim=q?sovDDirectorAimD(r,d,q):null;if(!aim?.clear)continue;rows.push({d,score:Math.abs(angNorm(aim.az-d.bodyYawRad))+Math.abs(aim.el-d.elevationRad)});}
 rows.sort((a,b)=>a.score-b.score||a.d.id.localeCompare(b.d.id));const pick=rows[0]?.d;if(!pick)return {ok:false,reason:operationalFree?'MR90_ILLUMINATION_GEOMETRY_BLOCKED':'MR90_TARGET_CHANNELS_EXHAUSTED'};
 pick.assignedTrackId=id;pick.settleRemainingS=SOV_D_MR90_SPEC.settleS;pick.holdReason='SLEW';sovDEventD(s,'MR90_TARGET_ASSIGNED',{directorId:pick.id,trackId:id});return {ok:true,director:pick,shared:false};
}
function sovDReleaseUnusedDirectorD(s,d){if(d&&!d.supportedMissileIds.length&&!d.pendingLauncherIds.length){d.assignedTrackId=null;d.emissionActive=false;d.aligned=false;d.holdReason='UNASSIGNED';}}

// D4 — narrow, owner-local natural self-defence adapter.
//
// This is deliberately not an Aegis OODA port.  It consumes only the owning
// ship's accepted observer tracks, proves a strict inbound-ASM geometry, and
// submits one command to the already-authoritative M-22 queue.  It never
// changes track identity/authority and never resolves a track to a truth
// entity.  The one-tick object-identity token prevents the public/manual port
// (or a stale internal command) from manufacturing AUTO authority.
const SOV_D_AUTO_DEFENCE_POLICY=Object.freeze({
 schema:'AEGIS_SOV_D_M22_AUTO_DEFENCE_POLICY_1',
 decisionPeriodTicks:12,maximumTrackAgeS:2,minimumClosureMps:25,
 maximumCpaM:700,maximumCpaTimeS:90,automaticPendingMaximumS:12,maximumCommandsPerDecision:1,
 provenance:'SIM_TUNED_NARROW_SELF_DEFENCE_POLICY__MEASURED_TRACKS_ONLY'
});
function sovDAutoDefenceStateD(s){
 return s.autoDefenceD??(s.autoDefenceD={schema:'AEGIS_SOV_D_M22_AUTO_DEFENCE_1',lastFrame:-1,evaluations:0,releases:0,holds:0,authorityToken:null,lastDecision:null,truthUsed:false});
}
function sovDAutoAuthorityValidD(r,command){
 const a=sovDStateD(r)?.autoDefenceD,t=command?._sovDAutoAuthorityTokenD;
 return !!a&&command?.automatic===true&&command?.mode==='AUTO'&&t!=null&&a.authorityToken===t&&t.ownerEntityId===r.entityId&&t.trackId===Number(command.trackId)&&t.step===simStepCounter;
}
function sovDAutoProtectionD(r,tr){
 const identity=normalizeTrackOperatorIdentityA3(tr?._operatorIdentity??tr?.identity);
 if(['FRIEND','NEUTRAL'].includes(identity))return {protected:true,reason:'PROTECTED_IDENTITY',identity};
 if(typeof heloFriendlyIffEvidenceE==='function'&&heloFriendlyIffEvidenceE(tr))return {protected:true,reason:'AUTHENTICATED_FRIENDLY_IFF',identity:'FRIEND'};
 const network=typeof networkProtectionG==='function'?networkProtectionG(r,tr):null;
 if(['FRIEND','NEUTRAL'].includes(network))return {protected:true,reason:'NETWORK_PROTECTED_IDENTITY',identity:network};
 const own=tr?._harpoonOwnC;
 if(own?.confirmed||String(tr?._a3AuthorityReason??'').includes('OWN_LAUNCH'))return {protected:true,reason:'STORED_OWN_LAUNCH_EVIDENCE',identity:'FRIEND'};
 return {protected:false,reason:null,identity};
}
function sovDAutoCandidateD(r,tr){
 const bad=reason=>({ok:false,reason,trackId:Number(tr?.trackId)}),q=sovDTrackStateD(r,tr?.trackId,SOV_D_AUTO_DEFENCE_POLICY.maximumTrackAgeS);
 if(!q)return bad('FCS_TRACK_STALE');
 const protection=sovDAutoProtectionD(r,tr);if(protection.protected)return bad(protection.reason);
 const classification=String(tr?.classification??''),missileEvidence=classification==='ASM'||tr?.isASM===true||['ASM','MISSILE'].includes(q.domain);
 if(!missileEvidence)return bad('OBSERVED_ASM_EVIDENCE_REQUIRED');
 const own=sovDPointStateD(r,{x:0,y:0,z:OWN_ALT_M}),rel={x:q.positionM.x-own.xM,y:q.positionM.y-own.yM,z:q.positionM.z-own.zM},rv={x:q.velocityMps.x-own.vxMps,y:q.velocityMps.y-own.vyMps,z:q.velocityMps.z-own.vzMps},rangeM=Math.hypot(rel.x,rel.y,rel.z);
 if(!(rangeM>0))return bad('INVALID_MEASURED_GEOMETRY');
 const dot=rel.x*rv.x+rel.y*rv.y+rel.z*rv.z,v2=rv.x*rv.x+rv.y*rv.y+rv.z*rv.z,closureMps=-dot/rangeM,tCpaS=v2>1?-dot/v2:Infinity;
 if(closureMps<SOV_D_AUTO_DEFENCE_POLICY.minimumClosureMps)return bad('NOT_CLOSING');
 if(!Number.isFinite(tCpaS)||tCpaS<0||tCpaS>SOV_D_AUTO_DEFENCE_POLICY.maximumCpaTimeS)return bad('CPA_TIME_OUTSIDE_SELF_DEFENCE');
 const cpaM=Math.hypot(rel.x+rv.x*tCpaS,rel.y+rv.y*tCpaS,rel.z+rv.z*tCpaS);
 if(cpaM>SOV_D_AUTO_DEFENCE_POLICY.maximumCpaM)return bad('CPA_OUTSIDE_SELF_DEFENCE');
 const rangeKm=rangeM/1000;
 if(rangeKm<SOV_D_9M38_SPEC.publicRangeKm.minimum)return bad('M22_MINIMUM_RANGE');
 if(rangeKm>SOV_D_9M38_SPEC.publicRangeKm.conditionalMaximum)return bad('M22_MAXIMUM_RANGE');
 if(q.positionM.z<SOV_D_9M38_SPEC.publicAltitudeM.minimum||q.positionM.z>SOV_D_9M38_SPEC.publicAltitudeM.maximumRange[1])return bad('M22_ALTITUDE_ENVELOPE');
 return {ok:true,trackId:q.trackId,trackNumber:q.trackNumber,track:q,classification,identity:protection.identity,rangeM,rangeKm,closureMps,tCpaS,cpaM,score:[tCpaS,cpaM,rangeM,q.trackId],authorityReason:'LOCAL_OBSERVED_INBOUND_ASM_SELF_DEFENCE',truthUsed:false};
}
function sovDAutoCandidatesD(r){
 const rows=[];for(const tr of r?.combatSystem?.trackManager?.tracks?.values?.()??[]){const q=sovDAutoCandidateD(r,tr);if(q.ok)rows.push(q);}
 rows.sort((a,b)=>a.tCpaS-b.tCpaS||a.cpaM-b.cpaM||a.rangeM-b.rangeM||a.trackId-b.trackId);return rows;
}
function sovDAutoCommittedD(s,trackId){
 const id=Number(trackId),d=s.directors.find(q=>q.assignedTrackId===id);return d?d.supportedMissileIds.length+d.pendingLauncherIds.length:0;
}
function sovDAutoQueueD(r,s,row){
 const a=sovDAutoDefenceStateD(s),token=Object.freeze({schema:'AEGIS_SOV_D_M22_AUTO_AUTHORITY_TOKEN_1',ownerEntityId:r.entityId,trackId:row.trackId,step:simStepCounter});a.authorityToken=token;
 try{return sovDQueueLaunchD(r,{weapon:'M22_9M38',trackId:row.trackId,observerShipId:r.entityId,mode:'AUTO',automatic:true,_sovDAutoAuthorityTokenD:token});}
 finally{a.authorityToken=null;}
}
function sovDAutoPhysicalReleaseGateD(r,l){
 if(l?.pending?.mode!=='AUTO')return {ok:true,automatic:false};
 if(r?.weapons?.executionD?.defenseE?.mode!=='AUTO')return {ok:false,reason:'AUTO_OFF'};
 if(typeof emconConsumerAllowsB==='function'&&!emconConsumerAllowsB(r,'AIR_SEARCH_VOLUME'))return {ok:false,reason:'AIR_SEARCH_EMCON_OR_OFFLINE'};
 const ageS=Math.max(0,(simStepCounter-Number(l.pending.requestedStep))*SIM_FIXED_DT);
 if(ageS>SOV_D_AUTO_DEFENCE_POLICY.automaticPendingMaximumS)return {ok:false,reason:'M22_AUTO_PENDING_EXPIRED'};
 const tr=sovDMeasuredTrackD(r,l.pending.trackId),candidate=sovDAutoCandidateD(r,tr);
 return candidate.ok?{ok:true,automatic:true,candidate}:{ok:false,reason:candidate.reason};
}
function sovDCancelPendingD(s,l,reason){
 const d=s.directors.find(q=>q.id===l.pending?.directorId),trackId=l.pending?.trackId??null;if(d)d.pendingLauncherIds=d.pendingLauncherIds.filter(id=>id!==l.id);
 const mode=l.pending?.mode??'UNKNOWN',eventKind=mode==='AUTO'?'M22_AUTO_RELEASE_CANCELLED':'M22_RELEASE_CANCELLED';l.pending=null;l.state=l.readyRound?'READY':l.magazineRounds?'HOLD':'EMPTY';l.holdReason=reason;sovDReleaseUnusedDirectorD(s,d);sovDEventD(s,eventKind,{launcherId:l.id,directorId:d?.id??null,trackId,mode,reason});
}
function sovDCancelAutoPendingD(s,l,reason){return sovDCancelPendingD(s,l,reason);}
function sovDAutoDefenceStepD(r,s){
 const a=sovDAutoDefenceStateD(s),frame=Math.floor(simStepCounter/Math.max(1,SOV_D_AUTO_DEFENCE_POLICY.decisionPeriodTicks));if(frame===a.lastFrame)return;a.lastFrame=frame;a.evaluations++;
 const mode=r?.weapons?.executionD?.defenseE?.mode;if(mode!=='AUTO'){a.holds++;a.lastDecision={step:simStepCounter,action:'HOLD',reason:'AUTO_OFF',truthUsed:false};return;}
 if(typeof emconConsumerAllowsB==='function'&&!emconConsumerAllowsB(r,'AIR_SEARCH_VOLUME')){a.holds++;a.lastDecision={step:simStepCounter,action:'HOLD',reason:'AIR_SEARCH_EMCON_OR_OFFLINE',truthUsed:false};return;}
 const rows=sovDAutoCandidatesD(r);if(!rows.length){a.holds++;a.lastDecision={step:simStepCounter,action:'HOLD',reason:'NO_OBSERVED_INBOUND_ASM',truthUsed:false};return;}
 let lastReason='NO_RELEASE_CAPACITY';
 for(const row of rows){
  if(sovDAutoCommittedD(s,row.trackId)>=SOV_D_MR90_SPEC.defaultMissilesPerTarget){lastReason='M22_DEFAULT_SALVO_POLICY_LIMIT';continue;}
  const q=sovDAutoQueueD(r,s,row);if(!q.ok){lastReason=q.reason??'M22_AUTO_RELEASE_REJECTED';continue;}
  a.releases++;a.lastDecision={step:simStepCounter,action:'QUEUE',trackId:row.trackId,launcherId:q.launcherId,directorId:q.directorId,reason:row.authorityReason,truthUsed:false};sovDEventD(s,'M22_AUTO_RELEASE_QUEUED',{trackId:row.trackId,launcherId:q.launcherId,directorId:q.directorId,authorityReason:row.authorityReason});return;
 }
 a.holds++;a.lastDecision={step:simStepCounter,action:'HOLD',reason:lastReason,truthUsed:false};
}

function sovDTrackGateD(r,trackId,options={}){
 const automaticRequested=options.automatic===true||options.mode==='AUTO',automaticAuthorized=sovDAutoAuthorityValidD(r,options);
 if(automaticRequested&&!automaticAuthorized)return {ok:false,reason:'M22_AUTO_AUTHORITY_REQUIRED'};
 const q=sovDTrackStateD(r,trackId);if(!q)return {ok:false,reason:'FCS_TRACK_STALE'};
 if(!automaticAuthorized&&!['HOSTILE','TRAINING_TARGET'].includes(q.identity))return {ok:false,reason:'IDENTITY_WITHHELD'};
 if(!['AIR','MISSILE'].includes(q.domain)&&q.domain!=='ASM')return {ok:false,reason:'AIR_TARGET_REQUIRED'};
 if(shipEquipmentOfflineV1(r))return {ok:false,reason:'SHIP_EQUIPMENT_OFFLINE'};
 const own=sovDPointStateD(r,{x:0,y:0,z:OWN_ALT_M}),rangeM=Math.hypot(q.positionM.x-own.xM,q.positionM.y-own.yM,q.positionM.z-own.zM),rangeKm=rangeM/1000;
 if(rangeKm<SOV_D_9M38_SPEC.publicRangeKm.minimum)return {ok:false,reason:'M22_MINIMUM_RANGE'};
 if(rangeKm>SOV_D_9M38_SPEC.publicRangeKm.conditionalMaximum)return {ok:false,reason:'M22_MAXIMUM_RANGE'};
 if(q.positionM.z<SOV_D_9M38_SPEC.publicAltitudeM.minimum||q.positionM.z>SOV_D_9M38_SPEC.publicAltitudeM.maximumRange[1])return {ok:false,reason:'M22_ALTITUDE_ENVELOPE'};
 return {ok:true,track:q,rangeM,rangeKm,truthUsed:false};
}
function sovDLauncherAimD(r,l,q){
 const p=sovDPredictTrackD(q),origin=sovDPointStateD(r,l.phaseCentreM),a=sovDBodyAnglesD(r,origin,p.positionM),minimum=sovDDegD(SOV_D_LAUNCHER_SPEC.minimumElevationDeg),maximum=sovDDegD(SOV_D_LAUNCHER_SPEC.maximumElevationDeg),el=clamp(a.el,minimum,maximum);
 // MS-196 launches on a safe rail angle; it is not required to point directly
 // at a low target before the guided round leaves the rail.
 return {...a,rawElevationRad:a.el,el,elevationClamped:Math.abs(el-a.el)>1e-12,clear:sovDMaskClearD(l.maskId,a.az,el),predicted:p};
}
function sovDLauncherChoiceD(r,s,q){
 const rows=[];for(const l of s.launchers){const op=sovDLauncherOperationalD(r,l),aim=sovDLauncherAimD(r,l,q);if(op.ok&&l.readyRound&&!l.pending&&aim.clear)rows.push({launcher:l,aim,score:Math.abs(angNorm(aim.az-l.bodyYawRad))+Math.abs(aim.el-l.elevationRad)});}
 rows.sort((a,b)=>a.score-b.score||a.launcher.id.localeCompare(b.launcher.id));return rows[0]??null;
}
function sovDQueueLaunchD(r,command={}){
 const s=sovDStateD(r);if(!s)return {ok:false,reason:'M22_RUNTIME_UNAVAILABLE'};const automatic=sovDAutoAuthorityValidD(r,command),gate=sovDTrackGateD(r,command.trackId,command);if(!gate.ok)return gate;
 sovDCleanupAssignmentsD(r,s);if(s.directors.reduce((n,d)=>n+d.supportedMissileIds.length+d.pendingLauncherIds.length,0)>=SOV_D_MR90_SPEC.workingTotalSupportedMissiles)return {ok:false,reason:'M22_SUPPORTED_MISSILE_LIMIT'};
 const choice=sovDLauncherChoiceD(r,s,gate.track);if(!choice)return {ok:false,reason:s.launchers.some(l=>l.readyRound&&!l.pending)?'M22_LAUNCH_GEOMETRY_BLOCKED':'M22_LAUNCHERS_BUSY'};
 const assignment=sovDAssignDirectorD(r,s,command.trackId,gate.track);if(!assignment.ok)return assignment;
 choice.launcher.pending={schema:'AEGIS_M22_PENDING_RELEASE_D_1',trackId:Number(command.trackId),directorId:assignment.director.id,requestedStep:simStepCounter,mode:automatic?'AUTO':'MANUAL',truthUsed:false};choice.launcher.state='AIM';choice.launcher.holdReason='SLEW';choice.launcher.settleRemainingS=SOV_D_LAUNCHER_SPEC.settleS;assignment.director.pendingLauncherIds.push(choice.launcher.id);
 sovDEventD(s,'M22_RELEASE_QUEUED',{launcherId:choice.launcher.id,directorId:assignment.director.id,trackId:Number(command.trackId)});
 return {ok:true,queued:true,launcherId:choice.launcher.id,directorId:assignment.director.id,trackId:Number(command.trackId)};
}
function sovDWeaponCommandD(shipId,command={}){
 const r=ENGAGEMENT_RUNTIME.ships.get(String(shipId));if(!r||!sovHullA(r)||r.executionState!=='PHYSICAL_ACTIVE')return {ok:false,reason:'PHYSICAL_SOV_REQUIRED'};
 if(!['M22','M22_9M38','9M38'].includes(String(command.weapon??'')))return {ok:false,reason:'WEAPON_NOT_INSTALLED'};
 if(Object.keys(command).some(k=>!['weapon','trackId','observerShipId','mode','automatic'].includes(k))||command.observerShipId!==r.entityId||!Number.isInteger(command.trackId))return {ok:false,reason:'OWNER_TRACK_ADDRESS_REQUIRED'};
 if(command.automatic||command.mode&&command.mode!=='MANUAL')return {ok:false,reason:'MANUAL_M22_AUTHORITY_REQUIRED'};
 return sovDQueueLaunchD(r,command);
}

function sovDRadioCorrectionAvailableD(r,m){
 if(!m||m.dead||m.alive===false||m.life+1e-9<SOV_D_9M38_SPEC.radioCorrectionBeginS)return false;const q=sovDTrackStateD(r,m.assignedTargetId);if(!q)return false;
 const d=sovDStateD(r)?.directors.find(x=>x.id===m._m22DirectorIdD);return !!d&&d.assignedTrackId===m.assignedTargetId&&!!d.operational?.emissionActive&&d.emissionActive&&d.aligned;
}
function sovDRadioCorrectionPacketD(r,m){
 if(!sovDRadioCorrectionAvailableD(r,m))return null;const q=sovDTrackStateD(r,m.assignedTargetId);if(!q)return null;
 const d=sovDStateD(r).directors.find(x=>x.id===m._m22DirectorIdD);
 return {schema:'AEGIS_M22_RADIO_CORRECTION_D_1',sourceId:'M22_RC:'+r.entityId+':'+d.id,sequence:(m._m22CorrectionSequenceD=(m._m22CorrectionSequenceD??0)+1),stateAtS:q.stateAtS,measuredAtS:q.measuredAtS,lastObservationAtS:q.lastObservationAtS,receivedAtS:simStepCounter*SIM_FIXED_DT,
  positionM:{...q.positionM},velocityMps:{...q.velocityMps},covariance6x6:q.covariance6x6?[...q.covariance6x6]:null,positionSigmaM:q.positionSigmaM,altitudeSigmaM:q.altitudeSigmaM,velocitySigmaMps:q.velocitySigmaMps,trackNumber:q.trackNumber,source:q.source,truthUsed:false};
}
function sovDWeaponLinkTrackD(r,id){
 const q=sovDTrackStateD(r,id);if(!q)return null;
 // Track-like compatibility DTO for the common link adapter.  Every mutable
 // array/object is cloned and no truth/entity reference crosses the boundary.
 return {trackId:q.trackId,trackNumber:q.trackNumber,x:metersToWorld(q.positionM.x),y:metersToWorld(q.positionM.y),z:q.positionM.z,vx:mpsToWorldSpeed(q.velocityMps.x),vy:mpsToWorldSpeed(q.velocityMps.y),vz:q.velocityMps.z,_kfP:q.covariance6x6?Float64Array.from(q.covariance6x6):null,confirmed:true,sensorDetected:true,sensorAge:q.sensorAgeS,sensorSource:q.source,classification:q.classification,fireControlQuality:q.fireControlQuality,trackQuality:q.trackQuality,kinematicQuality:q.kinematicQuality,identity:q.identity,_operatorIdentity:q.identity,domain:q.domain,truthUsed:false};
}
function sovDRadioCorrectionProviderD(r,m){return {schema:'AEGIS_M22_RADIO_CORRECTION_PROVIDER_D_1',launcherId:r.entityId,trackId:m.assignedTargetId,packet:()=>sovDRadioCorrectionPacketD(r,m),track:id=>sovDWeaponLinkTrackD(r,id),uplinkAvailable:()=>sovDRadioCorrectionAvailableD(r,m),downlinkAvailable:()=>false,truthUsed:false};}
function sovDIlluminatorWorldStateD(r,d){const q=sovDPointStateD(r,d.pivotM),frame=shipBodyFrameB(r),boresight=frame.vectorToWorld({x:Math.cos(d.elevationRad)*Math.cos(d.bodyYawRad),y:Math.cos(d.elevationRad)*Math.sin(d.bodyYawRad),z:Math.sin(d.elevationRad)});return {xM:q.xM,yM:q.yM,zM:q.zM,vxMps:q.vxMps,vyMps:q.vyMps,vzMps:q.vzMps,boresight,bodyYawRad:d.bodyYawRad,elevationRad:d.elevationRad,truthUsed:false};}
function sovDIlluminatorProviderD(r,m){return {schema:'AEGIS_M22_MR90_SARH_PROVIDER_D_1',profileId:'M22_MR90_SARH_D',assignedIlluminator:()=>sovDStateD(r)?.directors.find(q=>q.id===m._m22DirectorIdD)??null,illuminatorWorldState:(_m,d)=>sovDIlluminatorWorldStateD(r,d),illuminationAvailable:(_m,_cue,d)=>!!d?.operational?.emissionActive&&d.emissionActive&&d.aligned&&d.assignedTrackId===m.assignedTargetId,mountGain:(_m,d)=>d&&sovDMaskClearD(d.maskId,d.bodyYawRad,d.elevationRad)?clamp(Number(d.operational?.health)||0,0,1):0,boresight:(_m,d)=>sovDIlluminatorWorldStateD(r,d)?.boresight??null,truthUsed:false};}

function sovDCreateMissileD(r,s,l,d,q){
 const aim=sovDLauncherAimD(r,l,q),origin=sovDPointStateD(r,l.phaseCentreM),frame=shipBodyFrameB(r),dir=frame.vectorToWorld({x:Math.cos(aim.el)*Math.cos(aim.az),y:Math.cos(aim.el)*Math.sin(aim.az),z:Math.sin(aim.el)}),railSpeedMps=30,
  vxMps=origin.vxMps+dir.x*railSpeedMps,vyMps=origin.vyMps+dir.y*railSpeedMps,vzMps=origin.vzMps+dir.z*railSpeedMps,speedMps=Math.hypot(vxMps,vyMps,vzMps),heading=Math.atan2(vyMps,vxMps),pitch=Math.atan2(vzMps,Math.hypot(vxMps,vyMps)),id=++ENGAGEMENT_RUNTIME.world.navalWeaponSerialD;
 const m={id,spawnTime:simStepCounter*SIM_FIXED_DT*1000,ownerEntityId:r.entityId,ownerProfileId:r.profileId,ownerTrackKeyD:ownerTrackKeyD(r.entityId,q.trackId),assignedTargetId:q.trackId,
  x:metersToWorld(origin.xM),y:metersToWorld(origin.yM),z:origin.zM,vx:mpsToWorldSpeed(vxMps),vy:mpsToWorldSpeed(vyMps),vz:vzMps,speed:mpsToWorldSpeed(speedMps),heading,pitch,velAngle:heading,velPitch:pitch,
  vlsPhase:false,pitchoverPhase:false,state:'IOG',dlAlive:true,sarhAlive:false,seekerType:'SARH',seekerLocked:false,seekerLockType:null,seekerLockId:null,seekerAngle:heading,
  lastCmdX:metersToWorld(q.positionM.x),lastCmdY:metersToWorld(q.positionM.y),lastCmdZ:q.positionM.z,lastCmdVx:mpsToWorldSpeed(q.velocityMps.x),lastCmdVy:mpsToWorldSpeed(q.velocityMps.y),lastCmdVz:q.velocityMps.z,iogAge:q.sensorAgeS,
  closestKm:999,afterClosestTimer:0,proxArmRangeKm:sovDM22FuzeProfileD().armingRangeKm,proxArmed:false,proxMissDistKm:999,proxDetonated:false,missedTarget:false,life:0,maxLife:SOV_D_9M38_SPEC.maxLifeS,dead:false,alive:true,
  weaponType:'M22_9M38',_renderKindD:'M22',_renderWeaponTypeD:'M22_9M38',_visualProfileId:SOV_D_9M38_SPEC.profileId,_interceptWarheadKeyD:'M22_9M38',_m22LauncherIdD:l.id,_m22DirectorIdD:d.id,_m22OwnerRuntimeD:r,
  _launchPointD:{xM:origin.xM,yM:origin.yM,zM:origin.zM},_launchDirectionD:{...dir},_m22TravelM_D:0,_v1AllowLaunchGuidanceOverlap:false};
 m._weaponLinkProviderD=sovDRadioCorrectionProviderD(r,m);m._sarhProviderD=sovDIlluminatorProviderD(r,m);
 if(typeof s.commonSamD?.initializeCommonSamD!=='function')throw Error('SOV_D_COMMON_SAM_INITIALIZER_MISSING');
 s.commonSamD.initializeCommonSamD(m,SOV_D_9M38_SPEC.profileId);const ordnanceClass=r.faction==='FRIENDLY'?'FRIENDLY_ORDNANCE':r.faction==='HOSTILE'?'HOSTILE_ORDNANCE':'NEUTRAL_ORDNANCE';tagWorldEntityOwnershipV48Wip11A(m,ordnanceClass,r.entityId);r.weapons.executionD.sam.push(m);return m;
}
function sovDStartReloadD(s,l){
 l.readyRound=false;l.pending=null;l.reloadPhaseElapsedS=0;l.reloadElapsedS=0;l.holdReason=null;
 if(l.magazineRounds<=0){l.state='EMPTY';l.reloadPhaseIndex=-1;l.holdReason='NO_ROUNDS';sovDEventD(s,'MS196_EMPTY',{launcherId:l.id});return;}
 l.state=SOV_D_LAUNCHER_SPEC.reloadPhases[0].id;l.reloadPhaseIndex=0;sovDEventD(s,'MS196_RELOAD_BEGIN',{launcherId:l.id,remainingMagazine:l.magazineRounds});
}
function sovDAdvanceReloadD(s,l,dt){
 if(l.reloadPhaseIndex<0)return;let left=dt;while(left>1e-12&&l.reloadPhaseIndex>=0){const phase=SOV_D_LAUNCHER_SPEC.reloadPhases[l.reloadPhaseIndex],remain=Math.max(0,phase.durationS-l.reloadPhaseElapsedS),use=Math.min(left,remain);l.reloadPhaseElapsedS+=use;l.reloadElapsedS+=use;left-=use;if(l.reloadPhaseElapsedS+1e-12<phase.durationS)break;l.reloadPhaseIndex++;l.reloadPhaseElapsedS=0;if(l.reloadPhaseIndex>=SOV_D_LAUNCHER_SPEC.reloadPhases.length){l.reloadPhaseIndex=-1;l.reloadElapsedS=SOV_D_LAUNCHER_SPEC.cadenceS;if(l.magazineRounds>0){l.magazineRounds--;l.readyRound=true;l.state='READY';sovDEventD(s,'MS196_RELOAD_COMPLETE',{launcherId:l.id,remainingMagazine:l.magazineRounds});}else{l.state='EMPTY';l.holdReason='NO_ROUNDS';}break;}l.state=SOV_D_LAUNCHER_SPEC.reloadPhases[l.reloadPhaseIndex].id;sovDEventD(s,'MS196_RELOAD_PHASE',{launcherId:l.id,phase:l.state});}}
function sovDStepDirectorD(r,s,d,dt){
 d.operational=sovDDirectorOperationalD(r,d);if(d.assignedTrackId==null){d.emissionActive=false;d.aligned=false;d.holdReason='UNASSIGNED';observerC(r).rotors[d.id]=d.bodyYawRad;sovDPublishEmitterStateD(r,d);return;}
 const q=sovDTrackStateD(r,d.assignedTrackId);if(!q){d.emissionActive=false;d.aligned=false;d.holdReason='TRACK_STALE';sovDPublishEmitterStateD(r,d);return;}
 const p=sovDPredictTrackD(q),origin=sovDPointStateD(r,d.pivotM),a=sovDBodyAnglesD(r,origin,p.positionM),yaw=sovDStepAxisD(d.bodyYawRad,d.yawRateRadS,a.az,sovDDegD(SOV_D_MR90_SPEC.yawRateDegS),sovDDegD(SOV_D_MR90_SPEC.yawAccelDegS2),dt,true),pit=sovDStepAxisD(d.elevationRad,d.pitchRateRadS,a.el,sovDDegD(SOV_D_MR90_SPEC.pitchRateDegS),sovDDegD(SOV_D_MR90_SPEC.pitchAccelDegS2),dt,false);
 d.bodyYawRad=yaw.value;d.yawRateRadS=yaw.rate;d.elevationRad=pit.value;d.pitchRateRadS=pit.rate;const error=Math.hypot(yaw.error,pit.error),clear=sovDMaskClearD(d.maskId,d.bodyYawRad,d.elevationRad);
 if(error<sovDDegD(SOV_D_MR90_SPEC.beamHalfAngleDeg*.45)&&clear)d.settleRemainingS=Math.max(0,d.settleRemainingS-dt);else d.settleRemainingS=SOV_D_MR90_SPEC.settleS;
 d.aligned=d.settleRemainingS<=0&&clear;d.emissionActive=!!d.operational.emissionActive&&d.aligned;d.holdReason=!d.operational.allowed?(d.operational.reason??'EQUIPMENT_BLOCKED'):!clear?'GEOMETRY_BLOCKED':!d.aligned?'SLEW_SETTLE':'TRACK';observerC(r).rotors[d.id]=d.bodyYawRad;sovDPublishEmitterStateD(r,d);
}
function sovDStepLauncherD(r,s,l,dt){
 const op=sovDLauncherOperationalD(r,l);
 if(l.reloadPhaseIndex>=0){if(!op.ok){l.holdReason=op.reason;return;}l.holdReason=null;sovDAdvanceReloadD(s,l,dt);return;}if(!l.pending)return;
 const pendingAgeS=Math.max(0,(simStepCounter-Number(l.pending.requestedStep))*SIM_FIXED_DT),maximumPendingS=l.pending.mode==='AUTO'?SOV_D_AUTO_DEFENCE_POLICY.automaticPendingMaximumS:SOV_D_LAUNCHER_SPEC.pendingMaximumS;
 if(pendingAgeS>maximumPendingS){sovDCancelPendingD(s,l,l.pending.mode==='AUTO'?'M22_AUTO_PENDING_EXPIRED':'M22_PENDING_EXPIRED');return;}
 const autoGate=sovDAutoPhysicalReleaseGateD(r,l);if(!autoGate.ok){sovDCancelPendingD(s,l,autoGate.reason);return;}
 const releaseGate=l.pending.mode==='AUTO'?{ok:true,track:autoGate.candidate.track}:sovDTrackGateD(r,l.pending.trackId,{mode:'MANUAL'});
 if(!releaseGate.ok){sovDCancelPendingD(s,l,releaseGate.reason);return;}
 if(!op.ok){l.holdReason=op.reason;l.state='HOLD';return;}const q=releaseGate.track;
 const aim=sovDLauncherAimD(r,l,q),yaw=sovDStepAxisD(l.bodyYawRad,l.yawRateRadS,aim.az,sovDDegD(SOV_D_LAUNCHER_SPEC.yawRateDegS),sovDDegD(SOV_D_LAUNCHER_SPEC.yawAccelDegS2),dt,true),pit=sovDStepAxisD(l.elevationRad,l.pitchRateRadS,aim.el,sovDDegD(SOV_D_LAUNCHER_SPEC.pitchRateDegS),sovDDegD(SOV_D_LAUNCHER_SPEC.pitchAccelDegS2),dt,false);
 l.bodyYawRad=yaw.value;l.yawRateRadS=yaw.rate;l.elevationRad=pit.value;l.pitchRateRadS=pit.rate;const error=Math.hypot(yaw.error,pit.error),clear=sovDMaskClearD(l.maskId,l.bodyYawRad,l.elevationRad);
 if(error<sovDDegD(SOV_D_LAUNCHER_SPEC.aimToleranceDeg)&&clear)l.settleRemainingS=Math.max(0,l.settleRemainingS-dt);else l.settleRemainingS=SOV_D_LAUNCHER_SPEC.settleS;
 if(!clear){l.state='HOLD';l.holdReason='GEOMETRY_BLOCKED';return;}if(l.settleRemainingS>0){l.state='AIM';l.holdReason='SLEW_SETTLE';return;}
 const d=s.directors.find(x=>x.id===l.pending.directorId);if(!d?.operational?.allowed||!d.aligned){l.state='HOLD';l.holdReason=!d?.operational?.allowed?(d?.operational?.reason??'MR90_UNAVAILABLE'):'MR90_SLEW_SETTLE';return;}
 const missile=sovDCreateMissileD(r,s,l,d,q);d.supportedMissileIds.push(missile.id);d.pendingLauncherIds=d.pendingLauncherIds.filter(id=>id!==l.id);l.fireSerial++;l.lastLaunchStep=simStepCounter;s.launched++;sovDEventD(s,'M22_9M38_LAUNCHED',{launcherId:l.id,directorId:d.id,trackId:q.trackId,missileId:missile.id});sovDStartReloadD(s,l);r.mass.markWeaponsDirty('M22_9M38_FIRE');
}
function sovDStepD(r,dt){
 const s=sovDStateD(r);if(!s||!Number.isFinite(dt)||dt<=0)return;s.ticks++;
 sovDTrackAliasStepD(r,s);sovDCleanupAssignmentsD(r,s);sovDAutoDefenceStepD(r,s);for(const d of s.directors)sovDStepDirectorD(r,s,d,dt);for(const l of s.launchers)sovDStepLauncherD(r,s,l,dt);
 // Flight and contact are common-authority operations.  The parent integration
 // invokes updateMissile/navalMissileContactD exactly once for these rounds;
 // this provider step owns no second execution tick or second contact pass.
}
function sovDPrepareWeaponsD(r,e,context){
 // Parent integration makes SOV_C capability-based rather than exact-revision
 // based.  This call initializes and retains the existing four AK-630 mounts.
 if(typeof context?.initializeCommonSamD!=='function'||typeof context?.stepCommonSamD!=='function')throw Error('SOV_D_COMMON_SAM_ADAPTER_MISSING');
 const ciws=sovCPrepareWeaponsC(r,e,context);sovDNewStateD(r,e,context);r.mass?.markWeaponsDirty?.('M22_9M38_INITIALIZE');r.combatSystem.engagementControl.mode='MANUAL';
 const denied=()=>({ok:false,reason:'SOV_WEAPON_NOT_INSTALLED'});
 return {...ciws,step(dt){sovCStepC(r,dt);sovDStepD(r,dt);context.stepCommonSamD(dt);},launch(command){return ['M22','M22_9M38','9M38'].includes(String(command?.weapon??''))?sovDQueueLaunchD(r,command):denied();},attackPreviewH3:denied,attackRequestH3:denied,defenseMode:denied,operatorIdentity:denied,nativeM22:()=>sovDSnapshotD(r.entityId),authority:()=>({ok:false,reason:'M22_MANUAL_ONLY'})};
}

function sovDExportStateD(r){
 const s=sovDStateD(r);if(!s)return null;return {schema:SOV_D_SAVE_SCHEMA,profileRevision:SOV_D_PROFILE_REVISION,launchers:s.launchers.map(l=>({id:l.id,readyRound:!!l.readyRound,magazineRounds:l.magazineRounds,reloadPhaseIndex:l.reloadPhaseIndex,reloadPhaseElapsedS:l.reloadPhaseElapsedS,reloadElapsedS:l.reloadElapsedS,state:l.state})),truthUsed:false};
}
function sovDValidateSavedStateD(data){
 if(!data||data.schema!==SOV_D_SAVE_SCHEMA||data.profileRevision!==SOV_D_PROFILE_REVISION||!Array.isArray(data.launchers)||data.launchers.length!==SOV_D_LAUNCHERS.length)return {ok:false,reason:'M22_SAVE_SCHEMA'};
 const seen=new Set();for(const q of data.launchers){
  if(!SOV_D_LAUNCHERS.some(x=>x.id===q.id)||seen.has(q.id)||typeof q.readyRound!=='boolean'||!Number.isInteger(q.magazineRounds)||q.magazineRounds<0||q.magazineRounds>23||q.magazineRounds+(q.readyRound?1:0)>SOV_D_LAUNCHER_SPEC.roundsPerLauncher||!Number.isInteger(q.reloadPhaseIndex)||q.reloadPhaseIndex< -1||q.reloadPhaseIndex>=SOV_D_LAUNCHER_SPEC.reloadPhases.length||q.reloadPhaseIndex>=0&&q.readyRound||q.reloadPhaseIndex<0&&!q.readyRound&&q.magazineRounds>0||![q.reloadPhaseElapsedS,q.reloadElapsedS].every(Number.isFinite)||q.reloadPhaseElapsedS<0||q.reloadElapsedS<0||q.reloadElapsedS>SOV_D_LAUNCHER_SPEC.cadenceS+1e-9)return {ok:false,reason:'M22_SAVE_INVALID'};
  if(q.reloadPhaseIndex<0){if(Math.abs(q.reloadPhaseElapsedS)>1e-9)return {ok:false,reason:'M22_SAVE_PHASE_ELAPSED_WITHOUT_PHASE'};}
  else{const phase=SOV_D_LAUNCHER_SPEC.reloadPhases[q.reloadPhaseIndex],completed=SOV_D_LAUNCHER_SPEC.reloadPhases.slice(0,q.reloadPhaseIndex).reduce((n,p)=>n+p.durationS,0);if(q.magazineRounds<=0||q.reloadPhaseElapsedS>phase.durationS+1e-9||Math.abs(q.reloadElapsedS-(completed+q.reloadPhaseElapsedS))>1e-6)return {ok:false,reason:'M22_SAVE_RELOAD_TIMELINE'};}
  seen.add(q.id);
 }return {ok:true};
}
function sovDActiveCombatD(r,s=sovDStateD(r)){return !!s&&(s.launchers.some(l=>l.pending)||s.directors.some(d=>d.pendingLauncherIds.length||d.supportedMissileIds.length)||r.weapons.executionD.sam.some(m=>m?._m22OwnerRuntimeD===r&&!m.dead&&m.alive!==false));}
function sovDRestoreStateD(r,data){
 const valid=sovDValidateSavedStateD(data);if(!valid.ok)return valid;const s=sovDStateD(r);if(!s)return {ok:false,reason:'M22_RUNTIME_UNAVAILABLE'};if(sovDActiveCombatD(r,s))return {ok:false,reason:'M22_RESTORE_ACTIVE_COMBAT'};
 for(const row of data.launchers){const l=s.launchers.find(q=>q.id===row.id);l.readyRound=row.readyRound;l.magazineRounds=row.magazineRounds;l.reloadPhaseIndex=row.reloadPhaseIndex;l.reloadPhaseElapsedS=row.reloadPhaseElapsedS;l.reloadElapsedS=row.reloadElapsedS;l.state=row.reloadPhaseIndex>=0?SOV_D_LAUNCHER_SPEC.reloadPhases[row.reloadPhaseIndex].id:row.readyRound?'READY':'EMPTY';l.pending=null;l.holdReason=null;l.yawRateRadS=0;l.pitchRateRadS=0;l.settleRemainingS=0;}
 for(const d of s.directors){d.assignedTrackId=null;d.pendingLauncherIds=[];d.supportedMissileIds=[];d.emissionActive=false;d.aligned=false;d.holdReason='UNASSIGNED';d.yawRateRadS=0;d.pitchRateRadS=0;d.settleRemainingS=0;sovDPublishEmitterStateD(r,d);}delete s.trackAliasD;r.mass?.markWeaponsDirty?.('M22_9M38_RESTORE');return {ok:true};
}

function sovDSnapshotD(id='SHIP_SCENARIO_ENEMY_A'){
 const r=ENGAGEMENT_RUNTIME.ships.get(String(id)),s=sovDStateD(r);if(!r||!s)return null;
 return {schema:SOV_D_SCHEMA,ownerEntityId:r.entityId,profileId:r.profileId,profileRevision:r.context.profile.revision,truthFieldsExposed:false,
  inventory:{ready:s.launchers.reduce((n,l)=>n+(l.readyRound?1:0),0),magazine:s.launchers.reduce((n,l)=>n+l.magazineRounds,0),total:s.launchers.reduce((n,l)=>n+l.magazineRounds+(l.readyRound?1:0),0),launched:s.launched},
  launchers:s.launchers.map(l=>({id:l.id,nodeId:l.nodeId,state:l.state,readyRound:l.readyRound,magazineRounds:l.magazineRounds,totalRounds:l.magazineRounds+(l.readyRound?1:0),reloadPhaseIndex:l.reloadPhaseIndex,reloadElapsedS:l.reloadElapsedS,bodyYawRad:l.bodyYawRad,elevationRad:l.elevationRad,pending:l.pending?{...l.pending}:null,holdReason:l.holdReason,fireSerial:l.fireSerial,lastLaunchStep:l.lastLaunchStep})),
  directors:s.directors.map(d=>({id:d.id,equipmentId:d.equipmentId,nodeId:d.nodeId,assignedTrackId:d.assignedTrackId,supportedMissileIds:[...d.supportedMissileIds],pendingLauncherIds:[...d.pendingLauncherIds],bodyYawRad:d.bodyYawRad,elevationRad:d.elevationRad,aligned:d.aligned,emissionActive:d.emissionActive,holdReason:d.holdReason,decision:{allowed:!!d.operational?.allowed,reason:d.operational?.reason??d.holdReason}})),
  liveMissiles:r.weapons.executionD.sam.filter(m=>m._m22OwnerRuntimeD===r&&!m.dead&&m.alive!==false).map(m=>({id:m.id,trackId:m.assignedTargetId,launcherId:m._m22LauncherIdD,directorId:m._m22DirectorIdD,lifeS:m.life,state:m.state,sarhState:m._v1SarhState??null,radioCorrectionSequence:m._weaponLinkB3?.uplink?.rxSeq??0,radioCorrectionTxSequence:m._weaponLinkB3?.uplink?.txSeq??0,travelM:m._m22TravelM_D??0,truthUsed:false})),
  events:s.events.map((q,i)=>({seq:i+1,type:q.kind,...q})),ticks:s.ticks};
}
function sovDRenderSnapshotD(r){
 const s=sovDStateD(r);if(!s)return null;return {schema:SOV_D_RENDER_SCHEMA,physicsFeedback:false,
  launchers:s.launchers.map(l=>({id:l.id,nodeId:l.nodeId,restAzRad:l.restAzRad,bodyYawRad:l.bodyYawRad,elevationRad:l.elevationRad,readyRoundVisible:l.readyRound,phase:l.state,reload01:l.reloadPhaseIndex<0?(l.readyRound?1:0):clamp(l.reloadElapsedS/SOV_D_LAUNCHER_SPEC.cadenceS,0,1),fireSerial:l.fireSerial})),
  directors:s.directors.map(d=>({id:d.id,nodeId:d.nodeId,restAzRad:d.restAzRad,bodyYawRad:d.bodyYawRad,elevationRad:d.elevationRad,emissionActive:d.emissionActive,aligned:d.aligned}))};
}

window.__SOV_D__=Object.freeze({
 schema:SOV_D_SCHEMA,snapshot:sovDSnapshotD,renderSnapshot:id=>sovDRenderSnapshotD(ENGAGEMENT_RUNTIME.ships.get(String(id))),
 spec:()=>JSON.parse(JSON.stringify({missile:SOV_D_9M38_SPEC,launcher:SOV_D_LAUNCHER_SPEC,director:SOV_D_MR90_SPEC})),profile:()=>resolveShipProfile('SOVREMENNY_956'),
 command:(id,trackId)=>sovDWeaponCommandD(id,{weapon:'M22_9M38',trackId,observerShipId:String(id),mode:'MANUAL'}),
 exportState:id=>sovDExportStateD(ENGAGEMENT_RUNTIME.ships.get(String(id))),restoreState:(id,data)=>sovDRestoreStateD(ENGAGEMENT_RUNTIME.ships.get(String(id)),data),
 mask:(id,azDeg,elDeg)=>({clear:sovDMaskClearD(id,sovDDegD(azDeg),sovDDegD(elDeg)),source:SOV_D_RUNTIME_MASK.schema,truthUsed:false}),
 contract:()=>({authority:'FIXED_STEP_2D',rendererFeedback:false,launchers:2,roundsPerLauncher:24,targetChannels:6,midcourse:'PSEUDO_INERTIAL_RADIO_CORRECTION',terminal:'SARH_PN_ONLY',truthToGuidance:false})
});

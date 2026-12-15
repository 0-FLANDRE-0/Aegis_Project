#!/usr/bin/env python3
"""Deterministically build SOV_B from the accepted DEFENSE_OODA_A product."""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import re
from pathlib import Path


HERE = Path(__file__).resolve().parent


def replace_count(text: str, old: str, new: str, count: int, label: str) -> str:
    actual = text.count(old)
    if actual != count:
        raise SystemExit(f"{label}: expected {count} occurrences, found {actual}")
    return text.replace(old, new)


def extract(raw: bytes) -> tuple[bytes, re.Match[bytes]]:
    match = re.search(rb'(data-c55-index="13">)([^<]+)', raw)
    if not match:
        raise SystemExit("packed main data-c55-index=13 not found")
    return gzip.decompress(base64.b64decode(match.group(2))), match


def patch(text: str) -> str:
    runtime = (HERE / "sov_b_runtime.js").read_text().rstrip()
    marker = "function sovHullA(x){return typeof x==='string'?x==='SOVREMENNY_956':x?.profileId==='SOVREMENNY_956'||x?.id==='SOVREMENNY_956';}"
    text = replace_count(text, marker, runtime + "\n\n" + marker, 1, "SOV_B runtime insertion")

    text = replace_count(text,
        "]:profileId==='SOVREMENNY_956'?[]:null;",
        "]:profileId==='SOVREMENNY_956'?[\n    {consumerId:'AIR_SEARCH_VOLUME',equipmentId:'MR_710_FREGAT_MA'}\n  ]:null;",
        1, "SOV consumer binding")

    text = replace_count(text,
        "if(registry.physicalEmission!==false)for(const consumerId of EMCON_B_CONSUMER_IDS){const q=emconResolveConsumerBindingB(r,consumerId);if(!q.ok)errors.push(consumerId+':'+q.reason);}",
        "const required=registry.consumerIds??EMCON_B_CONSUMER_IDS;if(!Array.isArray(required)||required.length!==new Set(required).size||required.some(id=>!EMCON_B_CONSUMER_IDS.includes(id)))errors.push('CONSUMER_IDS');else if(registry.physicalEmission!==false)for(const consumerId of required){const q=emconResolveConsumerBindingB(r,consumerId);if(!q.ok)errors.push(consumerId+':'+q.reason);}",
        1, "partial capability binding validation")

    text = replace_count(text,
        "p.id='SOVREMENNY_956';p.revision='SOV_A_HULL_1';",
        "p.id='SOVREMENNY_956';p.revision='SOV_B_EARLY_MR710_1';",
        1, "SOV profile revision")
    text = replace_count(text,
        "variant:'REFERENCE_VIEWER_V9_1'",
        "variant:'EARLY_PROJECT_956_MR710_VIEWER_V9_1'",
        1, "SOV early variant")
    text = replace_count(text,
        "p.capabilities={npcOnly:true,allowedRoles:['ENEMY','NEUTRAL','UNASSIGNED'],sensors:false,weapons:false,electronicWarfare:false,aviation:false,scenarioNav:true};",
        "p.capabilities={npcOnly:true,allowedRoles:['ENEMY','NEUTRAL','UNASSIGNED'],sensors:true,weapons:false,electronicWarfare:false,aviation:false,scenarioNav:true};",
        1, "SOV sensor capability")
    text = replace_count(text,
        "hp.mast={name:'마스트',x:2.52,y:0,z:R.mastHeightM,hL:.8,hW:.8,hH:1};",
        "const fregatReg=sovFregatRegistrationB(R.sensorRegistration);if(!fregatReg)throw Error('SOV_B_FREGAT_REGISTRATION_MISSING');\n hp.fregat={name:'MR-710 Fregat-MA',x:fregatReg.simPosM[0],y:fregatReg.simPosM[1],z:fregatReg.simPosM[2],hL:1.8,hW:1.8,hH:1.7,installed:true,basis:'MODEL_REGISTRATION_VIEWER_V9_1'};\n hp.mast={name:'마스트',x:2.52,y:0,z:R.mastHeightM,hL:.8,hW:.8,hH:1};",
        1, "Fregat hardpoint")
    text = replace_count(text,
        "p.sensors={modelId:'SOV_NO_SENSORS_A',installed:[],source:'SIM_TUNED',spy1dv:{searchMaxRangeKm:0,snrReferenceRangeKm:0,heightM:0},spq9b:{searchMaxRangeKm:0,rpm:0,heightM:0},spg62:{destroyThresholdPct:0},bridgeMasterE:{band:'NONE',peakPowerKw:0,nominalRpm:0,searchMaxRangeKm:0}};",
        "p.sensors={modelId:SOV_FREGAT_B_SPEC.modelId,installed:[SOV_FREGAT_B_SPEC.equipmentId],source:'PUBLIC_SPEC_WIKIPEDIA_SECONDARY_PLUS_MODEL_REGISTRATION_PLUS_SIM_TUNED',fregat:JSON.parse(JSON.stringify(SOV_FREGAT_B_SPEC)),spy1dv:{searchMaxRangeKm:0,snrReferenceRangeKm:0,heightM:0},spq9b:{searchMaxRangeKm:0,rpm:0,heightM:0},spg62:{destroyThresholdPct:0},bridgeMasterE:{band:'NONE',peakPowerKw:0,nominalRpm:0,searchMaxRangeKm:0}};",
        1, "SOV sensor profile")
    text = replace_count(text,
        "p.equipment={registryId:'SOV_INACTIVE_ONLY_A',guns:[],closeIn:[],illuminators:[],secondaryRadars:[],ew:{pods:[],installed:false},inactiveHardpoints:R.inactiveHardpoints,sensorRegistration:R.sensorRegistration,emitters:shipEmitterSovRegistryA(R.sensorRegistration)};",
        "p.equipment={registryId:'SOV_EARLY_MR710_B',guns:[],closeIn:[],illuminators:[],secondaryRadars:[],ew:{pods:[],installed:false},inactiveHardpoints:R.inactiveHardpoints,sensorRegistration:R.sensorRegistration,emitters:shipEmitterSovRegistryB(R.sensorRegistration)};",
        1, "SOV equipment registry")
    text = replace_count(text,
        "p.renderer={builderId:'SOV_VIEWER9_1_THREE_A'",
        "p.renderer={builderId:'SOV_VIEWER9_1_THREE_B_FREGAT'",
        1, "SOV renderer revision")
    text = replace_count(text,
        "p.parity={baselineId:'DDG119_AND_CG52_HELI_F2',expectedBehavior:'EXISTING_SHIPS_UNCHANGED__SOV_NPC_HULL_ONLY'};",
        "p.parity={baselineId:'DEFENSE_OODA_A',expectedBehavior:'EXISTING_SHIPS_UNCHANGED__SOV_NPC_MR710_SENSOR_ONLY'};",
        1, "SOV parity contract")

    text = replace_count(text,
        "function resolveSensorSuite(id){return id==='SOV_NO_SENSORS_A'?sovDisabledSensorTemplateA():SHIP_SENSOR_MODEL_REGISTRY_V48_WIP09[String(id)]??null;}",
        "function resolveSensorSuite(id){return id==='SOV_NO_SENSORS_A'?sovDisabledSensorTemplateA():id===SOV_FREGAT_B_SPEC.modelId?sovFregatSensorTemplateB():SHIP_SENSOR_MODEL_REGISTRY_V48_WIP09[String(id)]??null;}",
        1, "SOV sensor suite resolution")

    text = replace_count(text,
        "rng:Object.fromEntries(['SPY','SPQ','NAV'].map(k=>[k,{state:rfSeedWip13A2('OBSERVER_C:'+BATTLESPACE_SEED+':'+r.entityId+':'+k),spare:null}])),\n    enabled:{SPY:!sovHullA(r),SPQ:!sovHullA(r),NAV:!sovHullA(r)},emcon:sovHullA(r),rotors:{SPQ:0,NAV:0},accumulator:0,cycles:0,serial:1,tickCount:0,lastTick:-1,",
        "rng:Object.fromEntries((sovHullA(r)?['SPY','SPQ','NAV','FREGAT']:['SPY','SPQ','NAV']).map(k=>[k,{state:rfSeedWip13A2('OBSERVER_C:'+BATTLESPACE_SEED+':'+r.entityId+':'+k),spare:null}])),\n    enabled:{SPY:!sovHullA(r),SPQ:!sovHullA(r),NAV:!sovHullA(r),...(sovHullA(r)?{FREGAT:true}:{})},emcon:r.initialEmconF??false,rotors:{SPQ:0,NAV:0,...(sovHullA(r)?{FREGAT:0}:{})},accumulator:0,...(sovHullA(r)?{fregatAccumulator:0,fregatDwells:0}:{}),cycles:0,serial:1,tickCount:0,lastTick:-1,",
        1, "Observer Fregat state")

    text = replace_count(text,
        "function observerExtractC(r,opts,{surfaceOnly=false,elevationObservable=true,source,center,exclude=null}={}){",
        "function observerExtractC(r,opts,{surfaceOnly=false,surfaceBiased=surfaceOnly,elevationObservable=true,source,center,exclude=null}={}){",
        1, "Observer measurement-only surface bias option")
    text = replace_count(text,
        "const evidence=shipboardRadarDomainEvidenceWip13B13(echo,{elevationObservable,surfaceBiased:surfaceOnly});",
        "const evidence=shipboardRadarDomainEvidenceWip13B13(echo,{elevationObservable,surfaceBiased});",
        1, "Observer surface bias use")

    old_step = """  for(const r of physicalShipsB()){
    if(sovNoEquipmentA(r))continue;const o=observerC(r);if(o.lastTick===simStepCounter)throw Error('OBSERVER_DOUBLE_TICK');o.lastTick=simStepCounter;o.tickCount++;
    for(const [id,tr]of o.tracks){tr.sensorAge+=dt;tr.ttl-=dt;tr.memActive=tr.sensorAge>OBSERVER_POLICY_C.coastS;tr.trackLifecycle=tr.memActive?'MEMORY':tr.sensorAge>.65?'COAST':tr.confirmed?'FIRM':'TENTATIVE';trackEkfPredict(tr,dt,{memory:tr.memActive});if(tr.ttl<=0||trackCovarianceMetrics(tr).posSigmaM>TRACK_FILTER_MODEL.dropPosSigmaM)o.tracks.delete(id);}
    o.accumulator+=dt;while(o.accumulator+1e-9>=o.model.spy1dv.schedulerCycleS){o.accumulator-=o.model.spy1dv.schedulerCycleS;observerSpyCycleC(r);}
    observerAuxStepC(r,dt,'SPQ');observerAuxStepC(r,dt,'NAV');drainOffboardC(r);
  }"""
    new_step = """  for(const r of physicalShipsB()){
    if(sovNoEquipmentA(r)&&!sovHasFregatSensorB(r))continue;const o=observerC(r);if(o.lastTick===simStepCounter)throw Error('OBSERVER_DOUBLE_TICK');o.lastTick=simStepCounter;o.tickCount++;
    for(const [id,tr]of o.tracks){tr.sensorAge+=dt;tr.ttl-=dt;tr.memActive=tr.sensorAge>OBSERVER_POLICY_C.coastS;tr.trackLifecycle=tr.memActive?'MEMORY':tr.sensorAge>.65?'COAST':tr.confirmed?'FIRM':'TENTATIVE';trackEkfPredict(tr,dt,{memory:tr.memActive});if(tr.ttl<=0||trackCovarianceMetrics(tr).posSigmaM>TRACK_FILTER_MODEL.dropPosSigmaM)o.tracks.delete(id);}
    if(sovHasFregatSensorB(r))observerFregatStepB(r,dt);else{
      o.accumulator+=dt;while(o.accumulator+1e-9>=o.model.spy1dv.schedulerCycleS){o.accumulator-=o.model.spy1dv.schedulerCycleS;observerSpyCycleC(r);}
      observerAuxStepC(r,dt,'SPQ');observerAuxStepC(r,dt,'NAV');
    }
    drainOffboardC(r);
  }"""
    text = replace_count(text, old_step, new_step, 1, "Observer SOV execution")

    text = replace_count(text,
        "function observerRenderStateC(r){const o=observerC(r);return {emconActive:o.emcon,mastLostV12:shipSystemDamageB(r,'MAST')>=80,spq9bLostV12:!o.enabled.SPQ,bridgeMasterELostV48Wip08:!o.enabled.NAV,spq9bAngleRad:o.rotors.SPQ,bridgeMasterEAngleRad:o.rotors.NAV,spq9bBeams:[],bridgeMasterEBeams:[],spyBeams:[]};}",
        "function observerRenderStateC(r){const o=observerC(r),fregat=sovHasFregatSensorB(r);return {emconActive:o.emcon,mastLostV12:shipSystemDamageB(r,'MAST')>=80,spq9bLostV12:!o.enabled.SPQ,bridgeMasterELostV48Wip08:!o.enabled.NAV,...(fregat?{fregatLostB:!o.enabled.FREGAT||observerHealthC(r,o.profile.geometry.hardpoints.fregat.name)<=.08}:{}),spq9bAngleRad:o.rotors.SPQ,bridgeMasterEAngleRad:o.rotors.NAV,...(fregat?{fregatAngleRad:o.rotors.FREGAT??0}:{}),spq9bBeams:[],bridgeMasterEBeams:[],spyBeams:[]};}",
        1, "Fregat render state")

    text = replace_count(text,
        "function observerCommandC(id,cmd){if(sovHullA(ENGAGEMENT_RUNTIME.ships.get(String(id))))return {ok:false,reason:'NO_SENSORS_INSTALLED'};\n  const r=ENGAGEMENT_RUNTIME.ships.get(id);if(!r||r===ACTIVE_SHIP_RUNTIME)return {ok:false,reason:'NONPLAYER_DIAGNOSTIC_ONLY'};\n  if(!cmd||Object.keys(cmd).some(k=>!['emcon','SPY','SPQ','NAV'].includes(k))||Object.values(cmd).some(v=>typeof v!=='boolean'))return {ok:false,reason:'INVALID_OBSERVER_COMMAND'};\n  if('emcon'in cmd)tacticalNoteOperatorH1(r,['radar']);const o=observerC(r);for(const [k,v]of Object.entries(cmd))if(k==='emcon')o.emcon=v;else o.enabled[k]=v;return {ok:true};\n}",
        "function observerCommandC(id,cmd){\n  const r=ENGAGEMENT_RUNTIME.ships.get(id),sovFregat=sovHasFregatSensorB(r);if(sovHullA(r)&&!sovFregat)return {ok:false,reason:'NO_SENSORS_INSTALLED'};\n  if(!r||r===ACTIVE_SHIP_RUNTIME)return {ok:false,reason:'NONPLAYER_DIAGNOSTIC_ONLY'};\n  const allowed=sovFregat?['emcon','FREGAT']:['emcon','SPY','SPQ','NAV'];\n  if(!cmd||Object.keys(cmd).some(k=>!allowed.includes(k))||Object.values(cmd).some(v=>typeof v!=='boolean'))return {ok:false,reason:'INVALID_OBSERVER_COMMAND'};\n  if('emcon'in cmd){const q=electronicCommandF(id,{emcon:cmd.emcon},'DIAGNOSTIC');if(!q.ok)return q;}\n  const o=observerC(r);for(const [k,v]of Object.entries(cmd))if(k!=='emcon')o.enabled[k]=v;return {ok:true};\n}",
        1, "SOV observer diagnostic command")

    text = replace_count(text,
        "if(sovNoEquipmentA(r)||registry?.physicalEmission===false){emconShadowResolveB(r,out);return out;}",
        "if(registry?.physicalEmission===false){emconShadowResolveB(r,out);return out;}",
        1, "SOV physical emitter enable")
    text = replace_count(text,
        "if(!own){observerC(r).emcon=sovHullA(r)?true:r.initialEmconF??false;e.context=createElectronicContextF(r,e,MK36_SRBOC);",
        "if(!own){observerC(r).emcon=r.initialEmconF??false;e.context=createElectronicContextF(r,e,MK36_SRBOC);",
        1, "SOV initial EMCON")
    text = replace_count(text,
        "function electronicCommandF(id,command,origin='OPERATOR'){if(sovHullA(ENGAGEMENT_RUNTIME.ships.get(String(id))))return {ok:false,reason:'NO_EW_INSTALLED'};",
        "function electronicCommandF(id,command,origin='OPERATOR'){const sov=ENGAGEMENT_RUNTIME.ships.get(String(id)),sovLifecycle=origin==='LIFECYCLE'&&command&&typeof command==='object'&&!Array.isArray(command)&&typeof command.emcon==='boolean'&&!command.noiseRequested&&!command.deceptionRequested&&!command.auto&&!command.autoAim,sovMasterOnly=command&&typeof command==='object'&&!Array.isArray(command)&&Object.keys(command).sort().join('|')==='emcon'&&typeof command.emcon==='boolean';if(sovHullA(sov)&&(!sovHasFregatSensorB(sov)||!(sovMasterOnly||sovLifecycle)))return {ok:false,reason:'NO_EW_INSTALLED'};",
        1, "SOV master EMCON through common electronic port")
    text = replace_count(text,
        "if(sovHullA(r)||shipEmitterRegistryA(r)?.physicalEmission===false)return {ok:false,reason:'REGISTERED_INACTIVE'};",
        "if(shipEmitterRegistryA(r)?.physicalEmission===false)return {ok:false,reason:'REGISTERED_INACTIVE'};",
        1, "SOV common EMCON detailed policy access")
    text = replace_count(text,
        "rotors:{SPQ:r===ACTIVE_SHIP_RUNTIME?spq9bRotorAngle:o.rotors.SPQ,NAV:r===ACTIVE_SHIP_RUNTIME?bridgeMasterERotorAngle:o.rotors.NAV},",
        "rotors:{SPQ:r===ACTIVE_SHIP_RUNTIME?spq9bRotorAngle:o.rotors.SPQ,NAV:r===ACTIVE_SHIP_RUNTIME?bridgeMasterERotorAngle:o.rotors.NAV,...(sovHasFregatSensorB(r)?{FREGAT:o.rotors.FREGAT??0}:{})},",
        1, "emitter Fregat rotor snapshot")
    text = replace_count(text,
        "beamAz:r.navigation.heading+(own?(q.rotorKey==='SPQ'?spq9bRotorAngle:bridgeMasterERotorAngle):o.rotors[q.rotorKey]),beamwidthDeg:q.beamwidthDeg??spec[q.beamwidthField],",
        "beamAz:q.passiveEsmAzimuthMode==='SCAN_FINGERPRINT_SIDELOBE_OMNI'?null:r.navigation.heading+(own?(q.rotorKey==='SPQ'?spq9bRotorAngle:bridgeMasterERotorAngle):o.rotors[q.rotorKey]),...(Number.isFinite(q.passiveEsmCovarianceScale)?{passiveEsmCovarianceScale:q.passiveEsmCovarianceScale}:{}),beamwidthDeg:q.beamwidthDeg??spec[q.beamwidthField],",
        1, "Fregat passive ESM sidelobe azimuth contract")
    text = replace_count(text,
        "bearing=angNorm(az+observerNormalC(e.rng)*deg(sigma));plots.push(esmCreateRawA(r,source,rx,bearing,el,sigma,snr,quality,range,op.profile));",
        "bearing=angNorm(az+observerNormalC(e.rng)*deg(sigma)),reportedSigma=sigma*Math.max(1,Number(source.passiveEsmCovarianceScale)||1);plots.push(esmCreateRawA(r,source,rx,bearing,el,reportedSigma,snr,quality,range,op.profile));",
        1, "Fregat passive ESM covariance contract")

    text = replace_count(text,
        "function fleetCommandG(id,c){const sov=ENGAGEMENT_RUNTIME.ships.get(id);if(sovHullA(sov))return sovFleetNavA(sov,c);",
        "function fleetCommandG(id,c){const sov=ENGAGEMENT_RUNTIME.ships.get(id);if(sovHullA(sov))return sovHasFregatSensorB(sov)?sovFleetCommandB(sov,c):sovFleetNavA(sov,c);",
        1, "SOV fleet NAV and EMCON routing")
    text = replace_count(text,
        "(r.role==='NEUTRAL'?'중립':'적')+' · 소브레멘니급 (NAV 전용)'",
        "(r.role==='NEUTRAL'?'중립':'적')+' · 소브레멘니급 (MR-710 · NAV/EMCON)'",
        1, "SOV fleet label")
    text = replace_count(text,
        "for(const id of ['fleetModeG','fleetTrackG','fleetIdentityG','fleetIdentifyG','fleetWeaponG','fleetGunG','fleetFireG','fleetEmconG','networkRadioG','networkShareG','networkDefenseG','networkEmconG']){const n=document.getElementById(id);if(n)n.disabled=off||(id==='fleetFireG'&&n.disabled);}",
        "for(const id of ['fleetModeG','fleetTrackG','fleetIdentityG','fleetIdentifyG','fleetWeaponG','fleetGunG','fleetFireG','networkRadioG','networkShareG','networkDefenseG','networkEmconG']){const n=document.getElementById(id);if(n)n.disabled=off||(id==='fleetFireG'&&n.disabled);}const emcon=document.getElementById('fleetEmconG');if(emcon)emcon.disabled=off&&!sovHasFregatSensorB(r);",
        1, "SOV fleet EMCON UI enable")

    text = replace_count(text,
        "view.syncShipFittings=function(){};view.syncMainGunVisualWip13B1=function(){};",
        "view.syncShipFittings=function(st){const q=this._sovAssetA?.nodes?.get('fregat_yaw');if(q){q.visible=!st?.radar?.fregatLostB;q.rotation.y=-(Number(st?.radar?.fregatAngleRad)||0);}};view.syncMainGunVisualWip13B1=function(){};",
        1, "Fregat visual sync")
    text = replace_count(text,
        "parked:[...this._sovAssetA.nodes.values()].every(n=>n.quaternion.x===0&&n.quaternion.y===0&&n.quaternion.z===0),noFunctionalMounts:",
        "nonSensorNodesParked:[...this._sovAssetA.nodes.entries()].filter(([id])=>id!=='fregat_yaw').every(([,n])=>n.quaternion.x===0&&n.quaternion.y===0&&n.quaternion.z===0),fregatPresentationOnly:Number.isFinite(this._sovAssetA.nodes.get('fregat_yaw')?.rotation.y),noFunctionalMounts:",
        1, "SOV renderer contract")

    text = replace_count(text,
        "o.textContent='956형 · 소브레멘니급 (비무장 NPC)'",
        "o.textContent='956형 · 소브레멘니급 (MR-710 센서 NPC)'",
        1, "enemy deployment label")
    text = replace_count(text,
        "select.add(new window.Option('956형 · 소브레멘니급 (비무장 NPC)','SOVREMENNY_956'))",
        "select.add(new window.Option('956형 · 소브레멘니급 (MR-710 센서 NPC)','SOVREMENNY_956'))",
        1, "neutral deployment label")
    text = replace_count(text,
        "document.getElementById('fleetInventoryG').textContent='센서 · 무장 · 전자전 없음 / NAV 전용';",
        "document.getElementById('fleetInventoryG').textContent='MR-710 Fregat-MA · 무장/ESM 없음 / NAV·EMCON';",
        1, "fleet sensor label")
    text = replace_count(text,
        "document.getElementById('fleetResultG').textContent='NPC 본체 · 자함 전환 불가';",
        "document.getElementById('fleetResultG').textContent=fleetOwnerOperatorG(r).lastResult||'NPC 본체 · 자함 전환 불가';",
        1, "SOV fleet command result")
    text = replace_count(text,
        "소브레멘니는 센서·무장·전자전이 없는 NPC입니다. 적·중립으로 배치하고 FLEET에서 NAV만 조작할 수 있습니다.",
        "소브레멘니는 MR-710 탐색레이더만 활성화된 비무장 NPC입니다. 적·중립으로 배치하고 FLEET에서 NAV와 EMCON을 조작할 수 있습니다.",
        1, "SOV deployment note")

    text = replace_count(text,
        "const layout=window.SovLayoutA;\n return {layout,boxes:",
        "boxes.push(sovMaterialBoxA({name:'MR-710 Fregat-MA',oX:2.522,oY:0,hL:1.8,hW:1.8,zMin:23.771,zMax:27.171,system:'AIR_SEARCH_SENSOR',targetId:'SOV_MR710_FREGAT_MA'}));\n const layout=window.SovLayoutA;\n return {layout,boxes:",
        1, "Fregat physical damage box")
    return text


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--js-output", type=Path)
    args = parser.parse_args()
    raw = args.baseline.read_bytes()
    js_raw, packed = extract(raw)
    candidate = patch(js_raw.decode("utf-8")).encode("utf-8")
    if args.js_output:
        args.js_output.write_bytes(candidate)
    blob = base64.b64encode(gzip.compress(candidate, compresslevel=9, mtime=0))
    out = raw[:packed.start(2)] + blob + raw[packed.end(2):]
    args.output.write_bytes(out)
    print(f"baseline_js_sha256={hashlib.sha256(js_raw).hexdigest()}")
    print(f"candidate_js_sha256={hashlib.sha256(candidate).hexdigest()}")
    print(f"candidate_html_bytes={len(out)}")
    print(f"candidate_html_sha256={hashlib.sha256(out).hexdigest()}")


if __name__ == "__main__":
    main()

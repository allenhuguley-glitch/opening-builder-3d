"""Regenerate the prebuilt (seed) models shipped with the program:  python build_seed_models.py <outdir>
(needs Blender's bpy module, or run each job with blender -b -P build_part.py -- job.json outdir)."""
import sys, os, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
JOBS = [
    {"family": "lever_cr_ml2000", "design": "Armstrong", "hand": "LH", "part_number": "ASA 626", "finish": "US26D", "name": "CorbinRusswin_ML2000-Armstrong_Lever_LH_v04"},
    {"family": "lever_cr_ml2000", "design": "Armstrong", "hand": "LH", "side": "inside", "part_number": "ASA 626", "finish": "US26D", "name": "CorbinRusswin_ML2000-ArmstrongInside_Lever_LH_v01"},
    {"family": "lever_cr_ml2000", "design": "Citation", "hand": "LH", "part_number": "CSA 626", "finish": "US26D", "name": "CorbinRusswin_ML2000-Citation_Lever_LH_v04"},
    {"family": "lever_cr_ml2000", "design": "Citation", "hand": "LH", "side": "inside", "part_number": "CSA 626", "finish": "US26D", "name": "CorbinRusswin_ML2000-CitationInside_Lever_LH_v01"},
    {"family": "lever_cr_ml2000", "design": "Lustra", "hand": "LH", "part_number": "LSA 626", "finish": "US26D", "name": "CorbinRusswin_ML2000-Lustra_Lever_LH_v02"},
    {"family": "lever_cr_ml2000", "design": "Lustra", "hand": "LH", "side": "inside", "part_number": "LSA 626", "finish": "US26D", "name": "CorbinRusswin_ML2000-LustraInside_Lever_LH_v01"},
    {"family": "lever_cr_ml2000", "design": "Newport", "hand": "LH", "part_number": "NSA 626", "finish": "US26D", "name": "CorbinRusswin_ML2000-Newport_Lever_LH_v04"},
    {"family": "lever_cr_ml2000", "design": "Newport", "hand": "LH", "side": "inside", "part_number": "NSA 626", "finish": "US26D", "name": "CorbinRusswin_ML2000-NewportInside_Lever_LH_v01"},
    {"family": "lever_cr_ml2000", "design": "Regis", "hand": "LH", "part_number": "RSA 626", "finish": "US26D", "name": "CorbinRusswin_ML2000-Regis_Lever_LH_v02"},
    {"family": "lever_cr_ml2000", "design": "Regis", "hand": "LH", "side": "inside", "part_number": "RSA 626", "finish": "US26D", "name": "CorbinRusswin_ML2000-RegisInside_Lever_LH_v01"},
    {"family": "lever_cr_ml2000_102", "part_number": "ML2000 Museo trim 102X", "finish": "US26D", "hand": "NA", "name": "CorbinRusswin_ML2000-102X_Lever_NA_v02", "screws": False},
    {"family": "hinge_pemko_fm", "length": 83, "part_number": "CFM83HD1", "finish": "628", "name": "Pemko_FM83HD1_ContHinge_NA_v01"},
    {"family": "hinge_pemko_fm", "length": 85, "part_number": "CFM85HD1", "finish": "628", "name": "Pemko_FM85HD1_ContHinge_NA_v01"},
    {"family": "hinge_pemko_fm", "length": 95, "part_number": "CFM95HD1", "finish": "628", "name": "Pemko_FM95HD1_ContHinge_NA_v01"},
    {"family": "hinge_pemko_fm", "length": 107, "part_number": "CFM107HD1", "finish": "628", "name": "Pemko_FM107HD1_ContHinge_NA_v01"},
    {"family": "hinge_pemko_fm", "length": 119, "part_number": "CFM119HD1", "finish": "628", "name": "Pemko_FM119HD1_ContHinge_NA_v01"},
    {"family": "hinge_qc", "qc": 4, "part_number": "TA2714 4-1/2 x 4-1/2 QC4 US26D", "finish": "US26D", "name": "McKinney_TA2714QC4-4.5x4.5_Hinge_NA_v02"},
    {"family": "hinge_qc", "qc": 8, "part_number": "TA2714 4-1/2 x 4-1/2 QC8 US26D", "finish": "US26D", "name": "McKinney_TA2714QC8-4.5x4.5_Hinge_NA_v02"},
    {"family": "hinge_qc", "qc": 12, "part_number": "TA2714 4-1/2 x 4-1/2 QC12 US26D", "finish": "US26D", "name": "McKinney_TA2714QC12-4.5x4.5_Hinge_NA_v02"},
    {"family": "hinge_5k", "spec": "TA2714 4-1/2 x 4-1/2", "part_number": "TA2714 4-1/2 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_TA2714-4.5x4.5_Hinge_NA_v01"},
    {"family": "hinge_5k", "spec": "TA2714 5 x 4-1/2", "part_number": "TA2714 5 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_TA2714-5x4.5_Hinge_NA_v01"},
    {"family": "hinge_5k", "spec": "TA2314 4-1/2 x 4-1/2", "part_number": "TA2314 4-1/2 x 4-1/2 US32D", "finish": "US32D", "name": "McKinney_TA2314-4.5x4.5_Hinge_NA_v01"},
    {"family": "hinge_5k", "spec": "BB1279 4-1/2 x 4-1/2", "part_number": "BB1279 4-1/2 x 4-1/2 US26D", "finish": "US26D", "name": "Hager_BB1279-4.5x4.5_Hinge_NA_v01"},
    {"family": "hinge_5k", "spec": "MPB79 4-1/2 x 4-1/2", "part_number": "MPB79 4-1/2 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_MPB79-4.5x4.5_Hinge_NA_v01"},
    {"family": "hinge_5k", "spec": "MPB68 5 x 4-1/2", "part_number": "MPB68 5 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_MPB68-5x4.5_Hinge_NA_v01"},
    {"family": "hinge_5k", "spec": "MPB99 5 x 4-1/2", "part_number": "MPB99 5 x 4-1/2 US32D", "finish": "US32D", "name": "McKinney_MPB99-5x4.5_Hinge_NA_v01"},
    {"family": "hinge_5k", "spec": "T4A3786 4-1/2 x 4-1/2", "part_number": "T4A3786 4-1/2 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_T4A3786-4.5x4.5_Hinge_NA_v01"},
    {"family": "hinge_5k", "spec": "T4A3786 5 x 4-1/2", "part_number": "T4A3786 5 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_T4A3786-5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "TA2895 4-1/2 x 4-1/2", "part_number": "TA2895 4-1/2 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_TA2895-4.5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "TA2895 5 x 4-1/2", "part_number": "TA2895 5 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_TA2895-5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "T4A3795 4-1/2 x 4-1/2", "part_number": "T4A3795 4-1/2 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_T4A3795-4.5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "T4A3795 5 x 4-1/2", "part_number": "T4A3795 5 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_T4A3795-5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "TA2774 4-1/2 x 4-1/2", "part_number": "TA2774 4-1/2 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_TA2774-4.5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "TA2774 5 x 4-1/2", "part_number": "TA2774 5 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_TA2774-5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "T4A3784 4-1/2 x 4-1/2", "part_number": "T4A3784 4-1/2 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_T4A3784-4.5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "TA2772 4-1/2 x 4-1/2", "part_number": "TA2772 4-1/2 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_TA2772-4.5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "TA2772 5 x 4-1/2", "part_number": "TA2772 5 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_TA2772-5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "T4A3782 4-1/2 x 4-1/2", "part_number": "T4A3782 4-1/2 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_T4A3782-4.5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "T4A3782 5 x 4-1/2", "part_number": "T4A3782 5 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_T4A3782-5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "T4A3789 5 x 4-1/2", "part_number": "T4A3789 5 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_T4A3789-5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "T4A3796 5 x 4-1/2", "part_number": "T4A3796 5 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_T4A3796-5x4.5_Hinge_NA_v01"},
    {"family": "hinge_mck_types", "spec": "1502 4-1/2 x 4-1/2", "part_number": "1502 4-1/2 x 4-1/2 US26D", "finish": "US26D", "name": "McKinney_1502-4.5x4.5_Hinge_NA_v01"},
    {"family": "lever_trim", "lever": "L", "rev": 2, "rose": "LN", "hand": "RH", "part_number": "LNL 26D (trim)", "finish": "US26D", "name": "Sargent_LNL_Lever_RH_v02"},
    {"family": "lever_sargent_lnl", "lever": "L", "rose": "LN", "hand": "RH", "part_number": "LNL 26D (trim)", "finish": "US26D", "name": "Sargent_LNL_Lever_RH_v06"},
    {"family": "lever_trim", "lever": "A", "rose": "LN", "hand": "RH", "part_number": "LNA 26D (trim)", "finish": "US26D", "name": "Sargent_LNA_Lever_RH_v01"},
    {"family": "lever_sargent_lna", "lever": "A", "rose": "LN", "hand": "RH", "part_number": "LNA 26D (trim)", "finish": "US26D", "name": "Sargent_LNA_Lever_RH_v06"},
    {"family": "lever_sargent_lna_v07", "lever": "A", "rose": "LN", "hand": "RH", "part_number": "LNA 26D (trim)", "finish": "US26D", "name": "Sargent_LNA_Lever_RH_v07"},
    {"family": "lever_sargent_lnb", "lever": "B", "rose": "LN", "hand": "RH", "part_number": "LNB 26D (trim)", "finish": "US26D", "name": "Sargent_LNB_Lever_RH_v03"},
    {"family": "lever_sargent_lnl_v07", "lever": "L", "rose": "LN", "hand": "RH", "part_number": "LNL 26D (trim)", "finish": "US26D", "name": "Sargent_LNL_Lever_RH_v07"},
    {"family": "lever_sargent_lnp_v02", "lever": "P", "rose": "LN", "hand": "RH", "part_number": "LNP 26D (trim)", "finish": "US26D", "name": "Sargent_LNP_Lever_RH_v02"},
    {"family": "lever_sargent_lne_v02", "lever": "E", "rose": "LN", "hand": "RH", "part_number": "LNE 26D (trim)", "finish": "US26D", "name": "Sargent_LNE_Lever_RH_v02"},
    {"family": "lever_sargent_lnf_v02", "lever": "F", "rose": "LN", "hand": "RH", "part_number": "LNF 26D (trim)", "finish": "US26D", "name": "Sargent_LNF_Lever_RH_v02"},
    {"family": "lever_sargent_lnf_v03", "lever": "F", "rose": "LN", "hand": "RH", "part_number": "LNF 26D (trim)", "finish": "US26D", "name": "Sargent_LNF_Lever_RH_v03"},
    {"family": "lever_sargent_lnf_v04", "lever": "F", "rose": "LN", "hand": "RH", "part_number": "LNF 26D (trim)", "finish": "US26D", "name": "Sargent_LNF_Lever_RH_v04"},
    {"family": "lever_sargent_lnf_v05", "lever": "F", "rose": "LN", "hand": "RH", "part_number": "LNF 26D (trim)", "finish": "US26D", "name": "Sargent_LNF_Lever_RH_v05"},
    {"family": "lever_sargent_lnj_v02", "lever": "J", "rose": "LN", "hand": "RH", "part_number": "LNJ 26D (trim)", "finish": "US26D", "name": "Sargent_LNJ_Lever_RH_v02"},
    {"family": "lever_trim", "lever": "B", "rose": "LN", "hand": "RH", "part_number": "LNB 26D (trim)", "finish": "US26D", "name": "Sargent_LNB_Lever_RH_v01"},
    {"family": "lever_trim", "lever": "E", "rose": "LN", "hand": "RH", "part_number": "LNE 26D (trim)", "finish": "US26D", "name": "Sargent_LNE_Lever_RH_v01"},
    {"family": "lever_trim", "lever": "F", "rose": "LN", "hand": "RH", "part_number": "LNF 26D (trim)", "finish": "US26D", "name": "Sargent_LNF_Lever_RH_v01"},
    {"family": "lever_trim", "lever": "J", "rose": "LN", "hand": "RH", "part_number": "LNJ 26D (trim)", "finish": "US26D", "name": "Sargent_LNJ_Lever_RH_v01"},
    {"family": "lever_trim", "lever": "P", "rose": "LN", "hand": "RH", "part_number": "LNP 26D (trim)", "finish": "US26D", "name": "Sargent_LNP_Lever_RH_v01"},
    {"family": "lever_trim", "lever": "W", "rose": "LN", "hand": "RH", "part_number": "LNW 26D (trim)", "finish": "US26D", "name": "Sargent_LNW_Lever_RH_v01"},
    {"family": "closer_351", "arm": "CPS", "part_number": "351 CPS EN", "finish": "EN", "hold_open": 105, "name": "Sargent_351-CPS_Closer_NA_v01"},
    {"family": "plate", "height": 10, "width": 34, "part_number": "K1050 10 x 34 US32D", "finish": "US32D", "name": "Rockwood_K1050-10x34_KickPlate_NA_v02"},
    {"family": "plate", "height": 10, "width": 34, "bevel": 0, "part_number": "K1050 10 x 34 US32D", "finish": "US32D", "name": "Rockwood_K1050-10x34_KickPlate_NA_v03"},
    {"family": "exit_80", "kind": "device", "model": "8800", "rail": "F", "hand": "RHR", "part_number": "8804F 32D", "finish": "US32D", "name": "Sargent_8800-F_ExitDevice_RHR_v02"},
    {"family": "exit_80", "kind": "device", "model": "PE8800", "rail": "F", "hand": "RHR", "part_number": "PE8804 F 32D RHR 649", "finish": "US32D", "name": "Sargent_PE8800-F_ExitDevice_RHR_v02"},
    {"family": "exit_80", "kind": "trim", "trim": "P704", "lever": "L", "hand": "RHR", "part_number": "P704 WEL 32D", "finish": "US32D", "name": "Sargent_P704WE-L_Trim_RHR_v02"},
    {"family": "closer_281", "arm": "CPS", "hold_open": 105, "part_number": "281 CPS EN", "finish": "EN", "name": "Sargent_281-CPS_Closer_NA_v01"},
    {"family": "lock_ml2000", "function": "ML2051", "hand": "RH", "part_number": "ML2051 (lock body) 626", "finish": "US26D", "name": "CorbinRusswin_ML2000-ML2051_LockBody_RH_v02",
     "param_sources": {"backset": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: 2-3/4 backset"}, "throw": {"from": "document", "where": "Corbin Russwin ML2000 catalog (MDI 1006326) p.3: latchbolt 3/4 throw"}, "front_h": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: front 8 (203.2)"}, "front_w": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: front mortise 1-1/4 +.015 (G, 1-3/4 door)"}, "front_screws": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: front screws 7-1/4 (184.2)"}, "lock_cl": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: CL lock 1-1/2 (38.1) above CL knob/lever"}, "latch_below": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: CL latch bolt 7/32 (5.6) below CL lock"}, "cyl_above": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: CL cylinder 3-5/8 (92.1) above CL knob/lever"}, "turn_below_cyl": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: turnpiece 1-3/16 (30.2) below CL cylinder"}, "mortise_d": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: mortise *4-1/2 (114) deep"}, "mortise_h": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: mortise 5-5/8 (142.9) high"}, "mortise_w": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: mortise J 1-1/16 (27) wide, 1-3/4 door"}, "strike_h": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: strike 4-7/8 (123.8)"}, "strike_screws": {"from": "document", "where": "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1: strike screws 4-1/8 (104.8)"}}},
    {"family": "closer_dc8000", "mount": "parallel", "arm": "688F95", "part_number": "DC8210 688F95 689", "finish": "689", "name": "CorbinRusswin_DC8210-688F95_Closer_NA_v01"},
    {"family": "lock_8200", "function": "8204", "hand": "RH", "part_number": "8204 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8204_LockBody_RH_v03"},
    {"family": "lock_8200", "function": "8204", "hand": "RH", "strike": False, "armor_hole": False, "catalog_p6": True, "catalog_p6_holes": True, "part_number": "8204 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8204_LockBody_RH_v04"},
    {"family": "lock_8200", "function": "8205", "hand": "RH", "part_number": "8205 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8205_LockBody_RH_v03"},
    {"family": "lock_8200_set", "kind": "set", "body": "Sargent_8200-8205_LockBody_RH_v04", "function": "8205", "hand": "RH", "lever": "L", "rose": "LN", "part_number": "8205-LNL 26D", "trim_part_number": "LNL 26D (trim)", "finish": "US26D", "name": "Sargent_8205-LNL_Lockset_RH_v06", "trim_family": "lever_sargent_lnl", "trim_spec": "LNL"},
    {"family": "lock_8200", "function": "8205", "hand": "RH", "strike": False, "armor_hole": False, "catalog_p6": True, "catalog_p6_holes": True, "part_number": "8205 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8205_LockBody_RH_v04"},
    {"family": "lock_8200", "function": "8206", "hand": "RH", "part_number": "8206 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8206_LockBody_RH_v03"},
    {"family": "lock_8200", "function": "8206", "hand": "RH", "strike": False, "armor_hole": False, "catalog_p6": True, "catalog_p6_holes": True, "part_number": "8206 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8206_LockBody_RH_v04"},
    {"family": "lock_8200", "function": "8213", "hand": "RH", "part_number": "8213 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8213_LockBody_RH_v03"},
    {"family": "lock_8200", "function": "8213", "hand": "RH", "strike": False, "armor_hole": False, "catalog_p6": True, "catalog_p6_holes": True, "part_number": "8213 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8213_LockBody_RH_v04"},
    {"family": "lock_8200", "function": "8231", "hand": "RH", "part_number": "8231 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8231_LockBody_RH_v03"},
    {"family": "lock_8200", "function": "8231", "hand": "RH", "strike": False, "armor_hole": False, "catalog_p6": True, "catalog_p6_holes": True, "part_number": "8231 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8231_LockBody_RH_v04"},
    {"family": "lock_8200", "function": "8236", "hand": "RH", "part_number": "8236 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8236_LockBody_RH_v03"},
    {"family": "lock_8200", "function": "8236", "hand": "RH", "strike": False, "armor_hole": False, "catalog_p6": True, "catalog_p6_holes": True, "part_number": "8236 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8236_LockBody_RH_v04"},
    {"family": "lock_8200", "function": "8237", "hand": "RH", "part_number": "8237 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8237_LockBody_RH_v03"},
    {"family": "lock_8200", "function": "8237", "hand": "RH", "strike": False, "armor_hole": False, "catalog_p6": True, "catalog_p6_holes": True, "part_number": "8237 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8237_LockBody_RH_v04"},
    {"family": "lock_8200", "function": "8238", "hand": "RH", "part_number": "8238 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8238_LockBody_RH_v03"},
    {"family": "lock_8200", "function": "8238", "hand": "RH", "strike": False, "armor_hole": False, "catalog_p6": True, "catalog_p6_holes": True, "part_number": "8238 (lock body) 26D", "finish": "US26D", "name": "Sargent_8200-8238_LockBody_RH_v04"},
    {"family": "lock_10x", "kind": "body", "function": "10XG05", "hand": "RH", "part_number": "10XG05 (lock body) 26D", "finish": "US26D", "name": "Sargent_10X-10XG05_LockBody_RH_v01"},
    {"family": "lock_10x", "kind": "body", "function": "10XG05", "hand": "RH", "strike": False, "part_number": "10XG05 (lock body) 26D", "finish": "US26D", "name": "Sargent_10X-10XG05_LockBody_RH_v02"},
    {"family": "lock_10x", "kind": "set", "function": "10XG05", "hand": "RH", "part_number": "10XG05 LL 26D", "finish": "US26D", "name": "Sargent_10XG05-LL_Lockset_RH_v01"},
    {"family": "lock_10x", "kind": "set", "function": "10XG05", "hand": "RH", "strike": False, "part_number": "10XG05 LL 26D", "finish": "US26D", "name": "Sargent_10XG05-LL_Lockset_RH_v02"},
    {"family": "threshold", "length": 36, "part_number": "171A x 36", "finish": "689", "name": "Pemko_171A-36_Threshold_NA_v01"},
]
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "models")
os.makedirs(out, exist_ok=True)
py = sys.executable
# Each job is its own Blender process writing only to its own tmp_<name> folder, so they run side by side
# (one per CPU core; OBM_JOBS=1 builds one at a time). Results are printed in the list's order; any failure stops
# the run with that job's log, as before.
from concurrent.futures import ThreadPoolExecutor
def build(j):
    p = os.path.join(out, j["name"] + ".job.json")
    json.dump(j, open(p, "w"))
    r = subprocess.run([py, os.path.join(HERE, "build_part.py"), p, out + "/tmp_" + j["name"]], capture_output=True, text=True)
    os.remove(p)
    return j, r
workers = int(os.environ.get("OBM_JOBS") or os.cpu_count() or 1)
failed = False
with ThreadPoolExecutor(max_workers=workers) as ex:
    for j, r in ex.map(build, JOBS):
        ok = "OBM_OK" in r.stdout
        print(("ok   " if ok else "FAIL ") + j["name"], flush=True)
        if not ok:
            print(r.stdout[-2000:], r.stderr[-2000:]); failed = True; break
        for ext in (".glb", ".json"):
            os.replace(os.path.join(out, "tmp_" + j["name"], j["name"] + ext), os.path.join(out, j["name"] + ext))
        import shutil; shutil.rmtree(os.path.join(out, "tmp_" + j["name"]))
    if failed:
        ex.shutdown(cancel_futures=True)
if failed:
    sys.exit(1)

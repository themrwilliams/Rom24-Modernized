/***************************************************************************
 *  Original Diku Mud copyright (C) 1990, 1991 by Sebastian Hammer,	   *
 *  Michael Seifert, Hans Henrik St{rfeldt, Tom Madsen, and Katja Nyboe.   *
 *									   *
 *  Merc Diku Mud improvments copyright (C) 1992, 1993 by Michael	   *
 *  Chastain, Michael Quan, and Mitchell Tse.				   *
 *									   *
 *  In order to use any part of this Merc Diku Mud, you must comply with   *
 *  both the original Diku license in 'license.doc' as well the Merc	   *
 *  license in 'license.txt'.  In particular, you may not remove either of *
 *  these copyright notices.						   *
 *									   *
 *  Much time and thought has gone into this software and you are	   *
 *  benefitting.  We hope that you share your changes too.  What goes	   *
 *  around, comes around.						   *
 ***************************************************************************/

#ifndef MAGIC_H
#define MAGIC_H

#include "merc.h"

 
/***************************************************************************
*	ROM 2.4 is copyright 1993-1998 Russ Taylor			   *
*	ROM has been brought to you by the ROM consortium		   *
*	    Russ Taylor (rtaylor@hypercube.org)				   *
*	    Gabrielle Taylor (gtaylor@hypercube.org)			   *
*	    Brian Moore (zump@rom.org)					   *
*	By using this code, you have agreed to follow the terms of the	   *
*	ROM license, in the file Rom24/doc/rom.license			   *
***************************************************************************/


/*
 * Spell functions.
 * Defined in spells.c.
 */
SPELL_FUN	spell_null;
SPELL_FUN	spell_acid_blast;
SPELL_FUN	spell_armor;
SPELL_FUN	spell_bless;
SPELL_FUN	spell_blindness;
SPELL_FUN	spell_burning_hands;
SPELL_FUN	spell_call_lightning;
SPELL_FUN	spell_calm;
SPELL_FUN	spell_cancellation;
SPELL_FUN	spell_cause_critical;
SPELL_FUN	spell_cause_light;
SPELL_FUN	spell_cause_serious;
SPELL_FUN	spell_change_sex;
SPELL_FUN	spell_chain_lightning;
SPELL_FUN	spell_charm_person;
SPELL_FUN	spell_chill_touch;
SPELL_FUN	spell_colour_spray;
SPELL_FUN	spell_continual_light;
SPELL_FUN	spell_control_weather;
SPELL_FUN	spell_create_food;
SPELL_FUN	spell_create_rose;
SPELL_FUN	spell_create_spring;
SPELL_FUN	spell_create_water;
SPELL_FUN	spell_cure_blindness;
SPELL_FUN	spell_cure_critical;
SPELL_FUN	spell_cure_disease;
SPELL_FUN	spell_cure_light;
SPELL_FUN	spell_cure_poison;
SPELL_FUN	spell_cure_serious;
SPELL_FUN	spell_curse;
SPELL_FUN	spell_demonfire;
SPELL_FUN	spell_detect_evil;
SPELL_FUN	spell_detect_good;
SPELL_FUN	spell_detect_hidden;
SPELL_FUN	spell_detect_invis;
SPELL_FUN	spell_detect_magic;
SPELL_FUN	spell_detect_poison;
SPELL_FUN	spell_dispel_evil;
SPELL_FUN	spell_dispel_good;
SPELL_FUN	spell_dispel_magic;
SPELL_FUN	spell_earthquake;
SPELL_FUN	spell_enchant_armor;
SPELL_FUN	spell_enchant_weapon;
SPELL_FUN	spell_energy_drain;
SPELL_FUN	spell_faerie_fire;
SPELL_FUN	spell_faerie_fog;
SPELL_FUN	spell_farsight;
SPELL_FUN	spell_fireball;
SPELL_FUN	spell_fireproof;
SPELL_FUN	spell_flamestrike;
SPELL_FUN	spell_floating_disc;
SPELL_FUN	spell_fly;
SPELL_FUN	spell_frenzy;
SPELL_FUN	spell_gate;
SPELL_FUN	spell_giant_strength;
SPELL_FUN	spell_harm;
SPELL_FUN	spell_haste;
SPELL_FUN	spell_heal;
SPELL_FUN	spell_heat_metal;
SPELL_FUN	spell_holy_word;
SPELL_FUN	spell_identify;
SPELL_FUN	spell_infravision;
SPELL_FUN	spell_invis;
SPELL_FUN	spell_know_alignment;
SPELL_FUN	spell_lightning_bolt;
SPELL_FUN	spell_locate_object;
SPELL_FUN	spell_magic_missile;
SPELL_FUN	spell_mass_healing;
SPELL_FUN	spell_mass_invis;
SPELL_FUN	spell_nexus;
SPELL_FUN	spell_pass_door;
SPELL_FUN	spell_plague;
SPELL_FUN	spell_poison;
SPELL_FUN	spell_portal;
SPELL_FUN	spell_protection_evil;
SPELL_FUN	spell_protection_good;
SPELL_FUN	spell_ray_of_truth;
SPELL_FUN	spell_recharge;
SPELL_FUN	spell_refresh;
SPELL_FUN	spell_remove_curse;
SPELL_FUN	spell_sanctuary;
SPELL_FUN	spell_shocking_grasp;
SPELL_FUN	spell_shield;
SPELL_FUN	spell_sleep;
SPELL_FUN	spell_slow;
SPELL_FUN	spell_stone_skin;
SPELL_FUN	spell_summon;
SPELL_FUN	spell_teleport;
SPELL_FUN	spell_ventriloquate;
SPELL_FUN	spell_weaken;
SPELL_FUN	spell_word_of_recall;
SPELL_FUN	spell_acid_breath;
SPELL_FUN	spell_fire_breath;
SPELL_FUN	spell_frost_breath;
SPELL_FUN	spell_gas_breath;
SPELL_FUN	spell_lightning_breath;
SPELL_FUN	spell_general_purpose;
SPELL_FUN	spell_high_explosive;

/* The rest of the command line, for spells that need it.  Set in magic.c. */
extern char *target_name;

#endif /* MAGIC_H */

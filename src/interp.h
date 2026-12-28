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
 
/***************************************************************************
*	ROM 2.4 is copyright 1993-1998 Russ Taylor			   *
*	ROM has been brought to you by the ROM consortium		   *
*	    Russ Taylor (rtaylor@hypercube.org)				   *
*	    Gabrielle Taylor (gtaylor@hypercube.org)			   *
*	    Brian Moore (zump@rom.org)					   *
*	By using this code, you have agreed to follow the terms of the	   *
*	ROM license, in the file Rom24/doc/rom.license			   *
***************************************************************************/

/* this is a listing of all the commands and command related data */

/* wrapper function for safe command execution */
void do_function (CHAR_DATA *ch, DO_FUN *do_fun, char *argument);

/* for command types */
#define ML 	MAX_LEVEL	/* implementor */
#define L1	MAX_LEVEL - 1  	/* creator */
#define L2	MAX_LEVEL - 2	/* supreme being */
#define L3	MAX_LEVEL - 3	/* deity */
#define L4 	MAX_LEVEL - 4	/* god */
#define L5	MAX_LEVEL - 5	/* immortal */
#define L6	MAX_LEVEL - 6	/* demigod */
#define L7	MAX_LEVEL - 7	/* angel */
#define L8	MAX_LEVEL - 8	/* avatar */
#define IM	LEVEL_IMMORTAL 	/* avatar */
#define HE	LEVEL_HERO	/* hero */

#define COM_INGORE	1


/*
 * Structure for a command in the command lookup table.
 */
struct	cmd_type
{
    char * const	name;
    DO_FUN *		do_fun;
    short		position;
    short		level;
    short		log;
    short              show;
};

/* the command table itself */
extern	const	struct	cmd_type	cmd_table	[];

/*
 * Command functions.
 * Defined in act_*.c (mostly).
 */
DO_FUN	do_advance;
DO_FUN	do_affects;
DO_FUN	do_afk;
DO_FUN	do_alia;
DO_FUN	do_alias;
DO_FUN	do_allow;
DO_FUN	do_answer;
DO_FUN	do_areas;
DO_FUN	do_at;
DO_FUN	do_auction;
DO_FUN	do_autoassist;
DO_FUN	do_autoexit;
DO_FUN	do_autogold;
DO_FUN	do_autolist;
DO_FUN	do_autoloot;
DO_FUN	do_autosac;
DO_FUN	do_autosplit;
DO_FUN	do_backstab;
DO_FUN	do_bamfin;
DO_FUN	do_bamfout;
DO_FUN	do_ban;
DO_FUN	do_bash;
DO_FUN	do_berserk;
DO_FUN	do_brandish;
DO_FUN	do_brief;
DO_FUN	do_bug;
DO_FUN	do_buy;
DO_FUN	do_cast;
DO_FUN	do_changes;
DO_FUN	do_channels;
DO_FUN	do_clone;
DO_FUN	do_close;
DO_FUN	do_commands;
DO_FUN	do_combine;
DO_FUN	do_compact;
DO_FUN	do_compare;
DO_FUN	do_consider;
DO_FUN	do_count;
DO_FUN	do_credits;
DO_FUN	do_deaf;
DO_FUN	do_delet;
DO_FUN	do_delete;
DO_FUN	do_deny;
DO_FUN	do_description;
DO_FUN	do_dirt;
DO_FUN	do_disarm;
DO_FUN	do_disconnect;
DO_FUN	do_down;
DO_FUN	do_drink;
DO_FUN	do_drop;
DO_FUN	do_dump;
DO_FUN	do_east;
DO_FUN	do_eat;
DO_FUN	do_echo;
DO_FUN	do_emote;
DO_FUN	do_enter;
DO_FUN	do_envenom;
DO_FUN	do_equipment;
DO_FUN	do_examine;
DO_FUN	do_exits;
DO_FUN	do_fill;
DO_FUN	do_flag;
DO_FUN	do_flee;
DO_FUN	do_follow;
DO_FUN	do_force;
DO_FUN	do_freeze;
DO_FUN	do_gain;
DO_FUN	do_get;
DO_FUN	do_give;
DO_FUN	do_gossip;
DO_FUN	do_goto;
DO_FUN	do_grats;
DO_FUN	do_group;
DO_FUN	do_groups;
DO_FUN	do_gtell;
DO_FUN	do_guild;
DO_FUN	do_heal;
DO_FUN	do_help;
DO_FUN	do_hide;
DO_FUN	do_holylight;
DO_FUN	do_idea;
DO_FUN	do_immtalk;
DO_FUN	do_incognito;
DO_FUN	do_clantalk;
DO_FUN	do_imotd;
DO_FUN	do_inventory;
DO_FUN	do_invis;
DO_FUN	do_kick;
DO_FUN	do_kill;
DO_FUN	do_list;
DO_FUN	do_load;
DO_FUN	do_lock;
DO_FUN	do_log;
DO_FUN	do_look;
DO_FUN	do_memory;
DO_FUN	do_mfind;
DO_FUN	do_mload;
DO_FUN	do_mset;
DO_FUN	do_mstat;
DO_FUN	do_mwhere;
DO_FUN	do_motd;
DO_FUN	do_murde;
DO_FUN	do_murder;
DO_FUN	do_music;
DO_FUN	do_newlock;
DO_FUN	do_news;
DO_FUN	do_nochannels;
DO_FUN	do_noemote;
DO_FUN	do_nofollow;
DO_FUN	do_noloot;
DO_FUN	do_north;
DO_FUN	do_noshout;
DO_FUN	do_nosummon;
DO_FUN	do_note;
DO_FUN	do_notell;
DO_FUN	do_ofind;
DO_FUN	do_oload;
DO_FUN	do_open;
DO_FUN	do_order;
DO_FUN	do_oset;
DO_FUN	do_ostat;
DO_FUN	do_outfit;
DO_FUN	do_owhere;
DO_FUN	do_pardon;
DO_FUN	do_password;
DO_FUN	do_peace;
DO_FUN	do_pecho;
DO_FUN	do_penalty;
DO_FUN	do_permban;
DO_FUN	do_pick;
DO_FUN	do_play;
DO_FUN	do_pmote;
DO_FUN	do_pose;
DO_FUN	do_pour;
DO_FUN	do_practice;
DO_FUN	do_prefi;
DO_FUN	do_prefix;
DO_FUN	do_prompt;
DO_FUN	do_protect;
DO_FUN	do_purge;
DO_FUN	do_put;
DO_FUN	do_quaff;
DO_FUN	do_question;
DO_FUN	do_qui;
DO_FUN	do_quiet;
DO_FUN	do_quit;
DO_FUN	do_quote;
DO_FUN	do_read;
DO_FUN	do_reboo;
DO_FUN	do_reboot;
DO_FUN	do_recall;
DO_FUN	do_recho;
DO_FUN	do_recite;
DO_FUN	do_remove;
DO_FUN	do_rent;
DO_FUN	do_replay;
DO_FUN	do_reply;
DO_FUN	do_report;
DO_FUN	do_rescue;
DO_FUN	do_rest;
DO_FUN	do_restore;
DO_FUN	do_return;
DO_FUN	do_rset;
DO_FUN	do_rstat;
DO_FUN	do_rules;
DO_FUN	do_sacrifice;
DO_FUN	do_save;
DO_FUN	do_say;
DO_FUN	do_scan;
DO_FUN	do_score;
DO_FUN	do_scroll;
DO_FUN	do_sell;
DO_FUN	do_set;
DO_FUN	do_shout;
DO_FUN	do_show;
DO_FUN	do_shutdow;
DO_FUN	do_shutdown;
DO_FUN	do_sit;
DO_FUN	do_skills;
DO_FUN	do_sla;
DO_FUN	do_slay;
DO_FUN	do_sleep;
DO_FUN	do_slookup;
DO_FUN	do_smote;
DO_FUN	do_sneak;
DO_FUN	do_snoop;
DO_FUN	do_socials;
DO_FUN	do_south;
DO_FUN	do_sockets;
DO_FUN	do_spells;
DO_FUN	do_split;
DO_FUN	do_sset;
DO_FUN	do_stand;
DO_FUN	do_stat;
DO_FUN	do_steal;
DO_FUN	do_story;
DO_FUN	do_string;
DO_FUN	do_switch;
DO_FUN	do_tell;
DO_FUN	do_time;
DO_FUN	do_title;
DO_FUN	do_train;
DO_FUN	do_transfer;
DO_FUN	do_trip;
DO_FUN	do_trust;
DO_FUN	do_typo;
DO_FUN	do_unalias;
DO_FUN	do_unlock;
DO_FUN	do_unread;
DO_FUN	do_up;
DO_FUN	do_value;
DO_FUN	do_visible;
DO_FUN	do_violate;
DO_FUN	do_vnum;
DO_FUN	do_wake;
DO_FUN	do_wear;
DO_FUN	do_weather;
DO_FUN	do_west;
DO_FUN	do_where;
DO_FUN	do_who;
DO_FUN	do_whois;
DO_FUN	do_wimpy;
DO_FUN	do_wizhelp;
DO_FUN	do_wizlock;
DO_FUN	do_wizlist;
DO_FUN	do_wiznet;
DO_FUN	do_worth;
DO_FUN	do_yell;
DO_FUN	do_zap;
DO_FUN	do_zecho;

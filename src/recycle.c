/***************************************************************************
 *  Original Diku Mud copyright (C) 1990, 1991 by Sebastian Hammer,        *
 *  Michael Seifert, Hans Henrik St{rfeldt, Tom Madsen, and Katja Nyboe.   *
 *                                                                         *
 *  Merc Diku Mud improvments copyright (C) 1992, 1993 by Michael          *
 *  Chastain, Michael Quan, and Mitchell Tse.                              *
 *                                                                         *
 *  In order to use any part of this Merc Diku Mud, you must comply with   *
 *  both the original Diku license in 'license.doc' as well the Merc       *
 *  license in 'license.txt'.  In particular, you may not remove either of *
 *  these copyright notices.                                               *
 *                                                                         *
 *  Much time and thought has gone into this software and you are          *
 *  benefitting.  We hope that you share your changes too.  What goes      *
 *  around, comes around.                                                  *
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

#include <sys/time.h>
#include <stdlib.h>
#include "merc.h"
#include "recycle.h"

/* creating and freeing notes */
NOTE_DATA *new_note( void )
{
    NOTE_DATA *note;

    note = alloc_mem( sizeof( *note ) );
    VALIDATE( note );
    return note;
}

void free_note( NOTE_DATA *note )
{
    if ( !IS_VALID( note ) )
	return;

    free_string( note->text );
    free_string( note->subject );
    free_string( note->to_list );
    free_string( note->date );
    free_string( note->sender );
    free( note );
}

/* creating and freeing ban structures */
BAN_DATA *new_ban( void )
{
    BAN_DATA *ban;

    ban = alloc_mem( sizeof( *ban ) );
    VALIDATE( ban );
    ban->name = &str_empty[0];
    return ban;
}

void free_ban( BAN_DATA *ban )
{
    if ( !IS_VALID( ban ) )
	return;

    free_string( ban->name );
    free( ban );
}

/* creating and freeing descriptors */
DESCRIPTOR_DATA *new_descriptor( void )
{
    DESCRIPTOR_DATA *d;

    d = alloc_mem( sizeof( *d ) );
    VALIDATE( d );
    return d;
}

void free_descriptor( DESCRIPTOR_DATA *d )
{
    if ( !IS_VALID( d ) )
	return;

    free_string( d->host );
    free( d->outbuf );
    free( d->showstr_head );
    free( d );
}

/* creating and freeing gen_data */
GEN_DATA *new_gen_data( void )
{
    GEN_DATA *gen;

    gen = alloc_mem( sizeof( *gen ) );
    VALIDATE( gen );
    return gen;
}

void free_gen_data( GEN_DATA *gen )
{
    if ( !IS_VALID( gen ) )
	return;

    free( gen );
}

/* creating and freeing extended descs */
EXTRA_DESCR_DATA *new_extra_descr( void )
{
    EXTRA_DESCR_DATA *ed;

    ed = alloc_mem( sizeof( *ed ) );

    ed->keyword = &str_empty[0];
    ed->description = &str_empty[0];
    VALIDATE( ed );
    return ed;
}

void free_extra_descr( EXTRA_DESCR_DATA *ed )
{
    if ( !IS_VALID( ed ) )
	return;

    free_string( ed->keyword );
    free_string( ed->description );
    free( ed );
}

/* creating and freeing affects */
AFFECT_DATA *new_affect( void )
{
    AFFECT_DATA *af;

    af = alloc_mem( sizeof( *af ) );
    VALIDATE( af );
    return af;
}

/*
 * Removed affects, waiting for free_removed_affects.  A loop over a list of
 * affects may still point to one: see affect_list_next.
 */
static AFFECT_DATA *removed_affects;

/*
 * The affect must already be out of its list.  Its next pointer is left
 * alone for affect_list_next.
 */
void free_affect( AFFECT_DATA *af )
{
    if ( !IS_VALID( af ) )
	return;

    INVALIDATE( af );
    af->next_removed = removed_affects;
    removed_affects = af;
}

/* Only call this from free_extracted. */
void free_removed_affects( void )
{
    AFFECT_DATA *af;

    while ( ( af = removed_affects ) != NULL )
    {
	removed_affects = af->next_removed;
	free( af );
    }
}

/* creating and freeing objects */
OBJ_DATA *new_obj( void )
{
    OBJ_DATA *obj;

    obj = alloc_mem( sizeof( *obj ) );
    VALIDATE( obj );

    return obj;
}

void free_obj( OBJ_DATA *obj )
{
    AFFECT_DATA *paf;
    EXTRA_DESCR_DATA *ed, *ed_next;

    if ( !IS_VALID( obj ) )
	return;

    for ( paf = obj->affected; paf != NULL; paf = paf->next )
	free_affect( paf );
    obj->affected = NULL;

    for ( ed = obj->extra_descr; ed != NULL; ed = ed_next )
    {
	ed_next = ed->next;
	free_extra_descr( ed );
    }
    obj->extra_descr = NULL;

    free_string( obj->name );
    free_string( obj->description );
    free_string( obj->short_descr );
    free_string( obj->owner );
    free_string( obj->material );
    free( obj );
}

/* creating and freeing characters */
CHAR_DATA *new_char( void )
{
    CHAR_DATA *ch;
    int i;

    ch = alloc_mem( sizeof( *ch ) );
    VALIDATE( ch );
    ch->name = &str_empty[0];
    ch->short_descr = &str_empty[0];
    ch->long_descr = &str_empty[0];
    ch->description = &str_empty[0];
    ch->prompt = &str_empty[0];
    ch->logon = current_time;
    ch->lines = PAGELEN;
    for ( i = 0; i < 4; i++ )
	ch->armor[i] = 100;
    ch->position = POS_STANDING;
    ch->hit = 20;
    ch->max_hit = 20;
    ch->mana = 100;
    ch->max_mana = 100;
    ch->move = 100;
    ch->max_move = 100;
    for ( i = 0; i < MAX_STATS; i++ )
    {
	ch->perm_stat[i] = 13;
	ch->mod_stat[i] = 0;
    }

    return ch;
}

void free_char( CHAR_DATA *ch )
{
    OBJ_DATA *obj;
    OBJ_DATA *obj_next;
    AFFECT_DATA *paf;

    if ( !IS_VALID( ch ) )
	return;

    if ( IS_NPC( ch ) )
	mobile_count--;

    for ( obj = ch->carrying; obj != NULL; obj = obj_next )
    {
	obj_next = obj->next_content;
	extract_obj( obj );
    }

    for ( paf = ch->affected; paf != NULL; paf = affect_list_next( paf ) )
	affect_remove( ch, paf );

    free_string( ch->name );
    free_string( ch->short_descr );
    free_string( ch->long_descr );
    free_string( ch->description );
    free_string( ch->prompt );
    free_string( ch->material );
    free_note( ch->pnote );
    free_gen_data( ch->gen_data );
    free_pcdata( ch->pcdata );

    free( ch );
    return;
}

PC_DATA *new_pcdata( void )
{
    PC_DATA *pcdata;

    pcdata = alloc_mem( sizeof( *pcdata ) );

    pcdata->buffer = g_string_new( NULL );

    VALIDATE( pcdata );
    return pcdata;
}

void free_pcdata( PC_DATA *pcdata )
{
    if ( !IS_VALID( pcdata ) )
	return;

    free_string( pcdata->pwd );
    free_string( pcdata->bamfin );
    free_string( pcdata->bamfout );
    free_string( pcdata->title );
    g_string_free( pcdata->buffer, true );
    free( pcdata );

    return;
}

/* stuff for setting ids */
long last_pc_id;
long last_mob_id;

long get_pc_id( void )
{
    int val;

    val = ( current_time <= last_pc_id ) ? last_pc_id + 1 : current_time;
    last_pc_id = val;
    return val;
}

long get_mob_id( void )
{
    last_mob_id++;
    return last_mob_id;
}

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

/* Password hashing. */

#include <crypt.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include "merc.h"

/*
 * Hash a new password with yescrypt and a random salt.
 * Returns NULL on failure.  The result is valid until the next call, and never
 * contains a tilde, which would end the string early in a player file.
 */
const char *hash_password( const char *password )
{
    const char *setting = crypt_gensalt( "$y$", 0, NULL, 0 );
    const char *hash;

    if ( setting == NULL )
	return NULL;

    /* On failure, crypt returns NULL or a string starting with '*'. */
    hash = crypt( password, setting );
    if ( hash == NULL || hash[0] == '*' )
	return NULL;

    return hash;
}

bool check_password( const char *password, const char *hash )
{
    const char *result = crypt( password, hash );

    return result != NULL && result[0] != '*' && !strcmp( result, hash );
}

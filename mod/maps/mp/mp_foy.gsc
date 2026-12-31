main()
{
    iprintlnbold("CoDUO-Coop 0.1.1: compatibility prototype loaded");
    level thread CoDUO_InstallCallbacks();
}

/*
    Wait for the stock UO gametype to save its original callbacks.
    A bounded wait avoids leaving a permanent script thread running when this
    map is launched with an unsupported gametype or an unexpected script setup.
*/
CoDUO_InstallCallbacks()
{
    for (i = 0; i < 200; i++)
    {
        if (isdefined(level.default_CallbackPlayerConnect) &&
            isdefined(level.default_CallbackPlayerDisconnect))
            break;

        wait 0.05;
    }

    if (!isdefined(level.default_CallbackPlayerConnect) ||
        !isdefined(level.default_CallbackPlayerDisconnect))
    {
        level.coop_install_failed = 1;
        iprintlnbold("CoDUO-Coop ERROR: stock player callbacks were not found");
        return;
    }

    if (isdefined(level.coop_callbacks_installed) &&
        level.coop_callbacks_installed)
        return;

    level.coop_player_count = 0;
    level.coop_required_players = 2;
    level.coop_target_max_players = 4;
    level.coop_objective_state = 0;
    level.coop_mod_version = "0.1.1";

    level.coop_default_player_connect = level.default_CallbackPlayerConnect;
    level.coop_default_player_disconnect = level.default_CallbackPlayerDisconnect;

    level.callbackPlayerConnect = ::CoDUO_PlayerConnect;
    level.callbackPlayerDisconnect = ::CoDUO_PlayerDisconnect;

    level.coop_callbacks_installed = 1;

    iprintlnbold("CoDUO-Coop 0.1.1: stock callbacks wrapped");
    iprintlnbold("Co-op objective: Rally the Squad - waiting for two players");
}

/*
    Register each accepted connect callback once, then immediately forward
    to the original UO handler. The stock handler owns the "begin" wait and
    its normal team/weapon menu loop; CoDUO must not consume that same event.
*/
CoDUO_PlayerConnect()
{
    if (!isdefined(self.coop_registered) || !self.coop_registered)
    {
        self.coop_registered = 1;
        level.coop_player_count = level.coop_player_count + 1;

        CoDUO_UpdateSquadObjective();

        // Replay current state to this joining player, not the whole server.
        self thread CoDUO_AnnounceCurrentObjective();
    }

    [[level.coop_default_player_connect]]();
}

/*
    iPrintLnBold exists as both a global broadcast and a UO player method.
    Use the player method here so a late join does not spam existing clients.
*/
CoDUO_AnnounceCurrentObjective()
{
    self endon("disconnect");
    wait 1.0;

    if (level.coop_objective_state == 1)
        self iprintlnbold("Co-op objective state: Rally the Squad complete");
    else
        self iprintlnbold("Co-op objective state: waiting for a second player");
}

/*
    Remove the player from the CoDUO roster before forwarding the stock
    disconnect callback. This makes our count update independent of any
    extra work performed by a gametype-specific stock disconnect handler.
*/
CoDUO_PlayerDisconnect()
{
    if (isdefined(self.coop_registered) && self.coop_registered)
    {
        self.coop_registered = 0;

        if (level.coop_player_count > 0)
            level.coop_player_count = level.coop_player_count - 1;
        else
            level.coop_player_count = 0;

        CoDUO_UpdateSquadObjective();
    }

    [[level.coop_default_player_disconnect]]();
}

/*
    This is a session-readiness test, not a campaign mission. Shared objective
    state is authoritative on the server and only announces real transitions.
*/
CoDUO_UpdateSquadObjective()
{
    if (level.coop_player_count >= level.coop_required_players)
    {
        if (level.coop_objective_state != 1)
        {
            level.coop_objective_state = 1;
            iprintlnbold("Co-op objective complete: Rally the Squad");
        }
    }
    else
    {
        if (level.coop_objective_state == 1)
        {
            level.coop_objective_state = 0;
            iprintlnbold("Co-op objective paused: two players are required");
        }
    }
}

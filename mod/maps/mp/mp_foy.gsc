main()
{
    iprintlnbold("CoDUO-Coop 0.1.0: prototype map script loaded");
    level thread CoDUO_InstallCallbacks();
}

/*
    Wait until the active gametype has saved its original callbacks.
    The level script then wraps only connect/disconnect and keeps the
    original gametype handlers callable.
*/
CoDUO_InstallCallbacks()
{
    for (;;)
    {
        if (isdefined(level.default_CallbackPlayerConnect) &&
            isdefined(level.default_CallbackPlayerDisconnect))
            break;

        wait 0.05;
    }

    if (isdefined(level.coop_callbacks_installed) &&
        level.coop_callbacks_installed)
        return;

    level.coop_player_count = 0;
    level.coop_required_players = 2;
    level.coop_supported_max_players = 4;
    level.coop_objective_state = 0;

    level.coop_default_player_connect = level.default_CallbackPlayerConnect;
    level.coop_default_player_disconnect = level.default_CallbackPlayerDisconnect;

    level.callbackPlayerConnect = ::CoDUO_PlayerConnect;
    level.callbackPlayerDisconnect = ::CoDUO_PlayerDisconnect;

    level.coop_callbacks_installed = 1;

    iprintlnbold("CoDUO-Coop: server callbacks installed");
    iprintlnbold("Co-op objective: Rally the Squad - waiting for two players");
}

/*
    Count the accepted connection callback without adding another waiter
    for the stock "begin" event. Some script VMs schedule event waiters
    competitively; taking the same event as the stock gametype could prevent
    its normal team/weapon menu handler from continuing.
*/
CoDUO_PlayerConnect()
{
    if (!isdefined(self.coop_registered) || !self.coop_registered)
    {
        self.coop_registered = 1;
        level.coop_player_count = level.coop_player_count + 1;

        CoDUO_UpdateSquadObjective();

        // Repeat the state after a short delay so a joining client can see it.
        self thread CoDUO_AnnounceCurrentObjective();
    }

    [[level.coop_default_player_connect]]();
}

CoDUO_AnnounceCurrentObjective()
{
    self endon("disconnect");
    wait 1.0;

    if (level.coop_objective_state == 1)
        iprintlnbold("Co-op objective state: Rally the Squad complete");
    else
        iprintlnbold("Co-op objective state: waiting for a second player");
}

/*
    Keep the stock disconnect notification/logging behaviour, then remove
    this player from the shared server-side roster.
*/
CoDUO_PlayerDisconnect()
{
    [[level.coop_default_player_disconnect]]();

    if (isdefined(self.coop_registered) && self.coop_registered)
    {
        self.coop_registered = 0;

        if (level.coop_player_count > 0)
            level.coop_player_count = level.coop_player_count - 1;

        CoDUO_UpdateSquadObjective();
    }
}

/*
    This is a deliberately small vertical-slice objective, not a campaign
    mission. The server owns the state and iprintlnbold broadcasts each state
    transition to everyone in the current multiplayer session.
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
        else
        {
            iprintlnbold("CoDUO-Coop: squad roster updated");
        }
    }
    else
    {
        if (level.coop_objective_state == 1)
        {
            level.coop_objective_state = 0;
            iprintlnbold("Co-op objective paused: two players are required");
        }
        else
        {
            iprintlnbold("CoDUO-Coop: waiting for a second player");
        }
    }
}

main()
{
    iprintlnbold("CoDUO-Coop 0.2.0: gameplay systems loading");
    level thread CoDUO_InstallCallbacks();
}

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
    level.coop_players = [];
    level.coop_next_player_id = 0;
    level.coop_squad_ready = 0;

    level.coop_mod_version = "0.2.0";
    level.coop_event_sequence = 0;
    level.coop_last_event_id = "none";
    level.coop_last_event_message = "";
    level.coop_fired_events = [];

    level.coop_objective_version = 0;
    level.coop_objectives = [];
    level.coop_objectives["foy_rally"] = spawnStruct();
    level.coop_objectives["foy_rally"].id = "foy_rally";
    level.coop_objectives["foy_rally"].title = "Rally at the first flag";
    level.coop_objectives["foy_rally"].state = "hidden";
    level.coop_objectives["foy_rally"].version = 0;
    level.coop_objectives["foy_rally"].required_interactions = 2;
    level.coop_objectives["foy_rally"].interaction_count = 0;

    level.coop_default_player_connect = level.default_CallbackPlayerConnect;
    level.coop_default_player_disconnect = level.default_CallbackPlayerDisconnect;
    level.callbackPlayerConnect = ::CoDUO_PlayerConnect;
    level.callbackPlayerDisconnect = ::CoDUO_PlayerDisconnect;
    level.coop_callbacks_installed = 1;

    iprintlnbold("CoDUO-Coop 0.2.0: stock callbacks wrapped");
    iprintlnbold("Co-op roster, player profiles and mission state are ready");

    level thread CoDUO_InstallMapInteractions();
}

CoDUO_PlayerConnect()
{
    if (!isdefined(self.coop_registered) || !self.coop_registered)
    {
        self.coop_registered = 1;
        level.coop_next_player_id = level.coop_next_player_id + 1;
        self.coop_player_id = level.coop_next_player_id;
        self.coop_life_state = "connected";
        self.coop_rally_touched = 0;

        self.coop_profile = spawnStruct();
        self.coop_profile.id = self.coop_player_id;
        self.coop_profile.name = self.name;
        self.coop_profile.state = "connected";
        self.coop_profile.team = "unknown";
        self.coop_profile.health = 0;
        self.coop_profile.origin = (0, 0, 0);
        self.coop_profile.current_weapon = "none";
        self.coop_profile.inventory = spawnStruct();
        self.coop_profile.reserve_ammo = spawnStruct();
        self.coop_profile.clip_ammo = spawnStruct();

        level.coop_players[level.coop_players.size] = self;
        level.coop_player_count = level.coop_players.size;
        CoDUO_UpdateSquadObjective();

        self thread CoDUO_PlayerLifecycle();
        self thread CoDUO_AnnounceCurrentState();

        CoDUO_BroadcastEvent(
            "player_join_" + self.coop_player_id,
            self.name + " joined the co-op session"
        );
    }

    [[level.coop_default_player_connect]]();
}

CoDUO_PlayerLifecycle()
{
    self endon("disconnect");

    for (;;)
    {
        new_state = "connected";

        if (isdefined(self.pers) && isdefined(self.pers["team"]))
            new_state = "begun";

        if (isdefined(self.sessionstate))
        {
            if (self.sessionstate == "dead")
                new_state = "dead";
            else if (self.sessionstate == "playing")
            {
                new_state = "spawned";
                if (isdefined(self.health) && self.health > 0)
                    new_state = "alive";
            }
            else if (self.sessionstate == "spectator" &&
                isdefined(self.pers) && isdefined(self.pers["team"]))
                new_state = "spectator";
        }

        CoDUO_SetPlayerLifeState(new_state);
        CoDUO_CapturePlayerState();
        wait 0.25;
    }
}

CoDUO_SetPlayerLifeState(new_state)
{
    if (isdefined(self.coop_life_state) &&
        self.coop_life_state == new_state)
        return;

    old_state = self.coop_life_state;
    self.coop_life_state = new_state;

    if (isdefined(self.coop_profile))
        self.coop_profile.state = new_state;

    if (new_state == "dead")
    {
        CoDUO_BroadcastEvent(
            "player_" + self.coop_player_id + "_dead",
            self.name + " is down"
        );
    }
    else if (new_state == "alive" && old_state == "dead")
    {
        CoDUO_BroadcastEvent(
            "player_" + self.coop_player_id + "_respawned",
            self.name + " is back in action"
        );
    }
}

CoDUO_CapturePlayerState()
{
    if (!isdefined(self.coop_profile))
        return;

    if (isdefined(self.health))
        self.coop_profile.health = self.health;

    self.coop_profile.origin = self.origin;
    self.coop_profile.state = self.coop_life_state;

    if (isdefined(self.pers) && isdefined(self.pers["team"]))
        self.coop_profile.team = self.pers["team"];

    if (isdefined(self.sessionstate) && self.sessionstate == "playing")
    {
        self.coop_profile.current_weapon = self getcurrentweapon();

        slots = [];
        slots[0] = "primary";
        slots[1] = "primaryb";
        slots[2] = "pistol";
        slots[3] = "grenade";
        slots[4] = "smokegrenade";
        slots[5] = "satchel";
        slots[6] = "binocular";

        for (i = 0; i < slots.size; i++)
        {
            slot = slots[i];
            self.coop_profile.inventory[slot] = self getWeaponSlotWeapon(slot);
            self.coop_profile.reserve_ammo[slot] = self getWeaponSlotAmmo(slot);
            self.coop_profile.clip_ammo[slot] = self getWeaponSlotClipAmmo(slot);
        }
    }
}

CoDUO_AnnounceCurrentState()
{
    self endon("disconnect");
    wait 1.0;

    objective = level.coop_objectives["foy_rally"];
    self iprintlnbold("CoDUO player session ID: " + self.coop_player_id);
    self iprintlnbold(
        "Mission objective v" + objective.version + ": " + objective.state
    );

    if (objective.state == "active")
        self iprintlnbold("Objective: rally at the first flag with your squad");
    else if (objective.state == "completed")
        self iprintlnbold("Objective complete: the squad secured the rally point");
    else if (objective.state == "paused")
        self iprintlnbold("Objective paused: waiting for two connected players");

    if (level.coop_event_sequence > 0)
    {
        self iprintlnbold(
            "Latest co-op event #" + level.coop_event_sequence +
            ": " + level.coop_last_event_message
        );
    }
}

CoDUO_PlayerDisconnect()
{
    if (isdefined(self.coop_registered) && self.coop_registered)
    {
        self.coop_registered = 0;
        self.coop_life_state = "disconnected";

        objective = level.coop_objectives["foy_rally"];
        if (self.coop_rally_touched && objective.state != "completed")
        {
            self.coop_rally_touched = 0;
            if (objective.interaction_count > 0)
                objective.interaction_count = objective.interaction_count - 1;
            else
                objective.interaction_count = 0;
        }

        new_players = [];
        for (i = 0; i < level.coop_players.size; i++)
        {
            if (level.coop_players[i] != self)
                new_players[new_players.size] = level.coop_players[i];
        }

        level.coop_players = new_players;
        level.coop_player_count = level.coop_players.size;

        CoDUO_BroadcastEvent(
            "player_leave_" + self.coop_player_id,
            self.name + " left the co-op session"
        );
        CoDUO_UpdateSquadObjective();
    }

    [[level.coop_default_player_disconnect]]();
}

CoDUO_UpdateSquadObjective()
{
    objective = level.coop_objectives["foy_rally"];

    if (level.coop_player_count >= level.coop_required_players)
    {
        level.coop_squad_ready = 1;

        if (objective.state == "hidden" || objective.state == "paused")
        {
            CoDUO_SetObjectiveState(
                "foy_rally",
                "active",
                "Squad ready: rally at the first Foy flag"
            );
        }

        if (objective.state == "active" &&
            objective.interaction_count >= objective.required_interactions)
        {
            CoDUO_SetObjectiveState(
                "foy_rally",
                "completed",
                "Rally point secured: two squad members reached the flag"
            );
            CoDUO_FireOnce(
                "foy_rally_secured",
                "The squad secured the rally point"
            );
        }
    }
    else
    {
        level.coop_squad_ready = 0;

        if (level.coop_player_count > 0 && objective.state == "hidden")
        {
            CoDUO_SetObjectiveState(
                "foy_rally",
                "paused",
                "Rally objective paused: waiting for a second player"
            );
        }
        else if (objective.state == "active")
        {
            CoDUO_SetObjectiveState(
                "foy_rally",
                "paused",
                "Rally objective paused: two connected players are required"
            );
        }
    }
}

CoDUO_SetObjectiveState(objective_id, new_state, message)
{
    if (!isdefined(level.coop_objectives[objective_id]))
        return;

    objective = level.coop_objectives[objective_id];
    if (objective.state == new_state)
        return;

    if (new_state != "hidden" && new_state != "active" &&
        new_state != "completed" && new_state != "failed" &&
        new_state != "paused")
        return;

    objective.state = new_state;
    level.coop_objective_version = level.coop_objective_version + 1;
    objective.version = level.coop_objective_version;

    CoDUO_BroadcastEvent(
        "objective_" + objective_id + "_v" + objective.version,
        message
    );
}

CoDUO_BroadcastEvent(event_id, message)
{
    level.coop_event_sequence = level.coop_event_sequence + 1;
    level.coop_last_event_id = event_id;
    level.coop_last_event_message = message;
    iprintlnbold(
        "Co-op event #" + level.coop_event_sequence + ": " + message
    );
}

CoDUO_FireOnce(event_id, message)
{
    if (isdefined(level.coop_fired_events[event_id]) &&
        level.coop_fired_events[event_id])
        return;

    level.coop_fired_events[event_id] = 1;
    CoDUO_BroadcastEvent(event_id, message);
}

CoDUO_InstallMapInteractions()
{
    rally_trigger = getent("flag1", "targetname");
    if (isdefined(rally_trigger))
    {
        rally_trigger thread CoDUO_RallyPointTrigger();
        iprintlnbold("CoDUO-Coop: Foy rally trigger connected");
    }
    else
        iprintlnbold("CoDUO-Coop WARNING: mp_foy flag1 trigger was not found");

    bell_trigger = getent("belltower_damage", "targetname");
    if (isdefined(bell_trigger))
    {
        bell_trigger thread CoDUO_BelltowerEvent();
        iprintlnbold("CoDUO-Coop: belltower event observer connected");
    }
    else
        iprintlnbold("CoDUO-Coop WARNING: belltower damage trigger was not found");
}

CoDUO_RallyPointTrigger()
{
    for (;;)
    {
        self waittill("trigger", player);

        if (!isdefined(player) || !isPlayer(player))
            continue;

        if (!isdefined(player.coop_registered) || !player.coop_registered)
            continue;

        if (!isdefined(player.sessionstate) ||
            player.sessionstate != "playing" ||
            !isdefined(player.health) || player.health <= 0)
            continue;

        objective = level.coop_objectives["foy_rally"];
        if (objective.state == "completed")
            continue;

        if (isdefined(player.coop_rally_touched) &&
            player.coop_rally_touched)
            continue;

        player.coop_rally_touched = 1;
        objective.interaction_count = objective.interaction_count + 1;

        player iprintlnbold(
            "Rally point reached (" + objective.interaction_count +
            "/" + objective.required_interactions + ")"
        );

        if (objective.state == "active" &&
            objective.interaction_count >= objective.required_interactions)
        {
            CoDUO_UpdateSquadObjective();
        }
        else
        {
            CoDUO_BroadcastEvent(
                "foy_rally_member_" + player.coop_player_id,
                player.name + " reached the Foy rally point"
            );
        }
    }
}

CoDUO_BelltowerEvent()
{
    self waittill("trigger");
    CoDUO_FireOnce(
        "foy_belltower_damaged",
        "Foy belltower struck: the original explosive response is active"
    );
}

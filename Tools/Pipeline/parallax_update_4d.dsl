(fn UpdateFromCamera ()
  (if (Variables|Default|GetParallaxEnabled)
    (bind pawn (Game|GetPlayerPawn :PlayerIndex 0))
    (Utilities|IsValid pawn
      (:"Is Valid"
        (bind cam (Utilities|Casting|CastToCameraComponent :Object (Actor|GetComponentbyClass :self pawn :ComponentClass "/Script/Engine.CameraComponent"))
          (:then
            (Variables|Default|SetCamLoc (Transformation|GetWorldLocation cam))
            (CallFunction|ApplyParallax))
          (:CastFailed)))
      (:"Is Not Valid"))))

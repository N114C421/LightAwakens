(fn ConstructionScript ()
  (Collision|SetCollisionProfileName (Variables|Default|GetCollision) "BlockAll")
  (Collision|SetCollisionProfileName (Variables|Default|GetVisual) "NoCollision")
  (Collision|SetCollisionProfileName (Variables|Default|GetHDVisual) "NoCollision")
  (Utilities|IsValid (Variables|Default|GetHDSprite)
    (:"Is Valid"
      (Sprite|SetSprite (Variables|Default|GetHDVisual) (Variables|Default|GetHDSprite))
      (Rendering|SetVisibility (Variables|Default|GetVisual) :bNewVisibility false)
      (Rendering|SetVisibility (Variables|Default|GetHDVisual) :bNewVisibility true)
      (Transformation|SetRelativeScale3D (Variables|Default|GetHDVisual)
        :NewScale3D (Math|Vector|MakeVector :X (/ (Variables|Default|GetUnitX) (Variables|Default|GetSpriteW)) :Y 1.0 :Z (/ (Variables|Default|GetUnitZ) (Variables|Default|GetSpriteH)))))
    (:"Is Not Valid"
      (Rendering|SetVisibility (Variables|Default|GetVisual) :bNewVisibility true)
      (Rendering|SetVisibility (Variables|Default|GetHDVisual) :bNewVisibility false))))

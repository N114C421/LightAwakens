(event EventBeginPlay
  (Actor|Tick|SetTickGroup :NewTickGroup "TG_PostUpdateWork")
  (CallFunction|UpdatefromCamera))
(event EventTick
  (CallFunction|UpdatefromCamera))

class Tags:
    # from ss14-datagen
    repr = "!repr"  # "actual value" (i.e. dict acting as a scalar)
    inheritance = "!inheritance"  # inheritance history
    partials = "!partials"  # partial application history
    partial_source = "!partial_source"  # partial source file identifier

    # jank that we shouldn't need to have
    tag = "!tag"  # unrecognized mappings
    RemoveMapping = "!RemoveMapping"  # !Remove with a mapping type as the value to match (rather than using !repr)


class RobustTags:
    # from RobustToolbox+downstreams
    type = "!type"  # C# type
    typeP = "!type:"
    PartialOnly = "!PartialOnly"  # Do not create a new prototype from this
    Index = "!Index"  # Insert at a specific index
    IndexP = "!Index:"
    CombineIndex = "!CombineIndex"  # Merge with a specific index
    CombineIndexP = "!CombineIndex:"
    Remove = "!Remove"  # Delete key (optionally matching a value)
    Clear = "!Clear"  # Delete all keys or items
    Append = "!Append"  # Does nothing (discarded) (#JustStarlightThings)

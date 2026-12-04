using System;
using UnityEngine;

namespace UnityDevelopTool.Tables {
    [Serializable]
    public sealed class UnityConfigRow {
        public string key;
        public string[] values;
        public string note;
    }

    [Serializable]
    public sealed class UnityConfigTable {
        public string name;
        public string kind;
        public string[] fields;
        public UnityConfigRow[] rows;

        public static UnityConfigTable Read(TextAsset source) {
            if (source == null) throw new ArgumentNullException(nameof(source));
            var table = JsonUtility.FromJson<UnityConfigTable>(source.text);
            if (table == null || table.fields == null || table.rows == null) {
                throw new FormatException("Expected fields and rows from convert_table.py.");
            }
            foreach (var row in table.rows) {
                if (row == null || row.values == null || row.values.Length != table.fields.Length) {
                    throw new FormatException("Value count differs from the field count.");
                }
            }
            return table;
        }
    }
}

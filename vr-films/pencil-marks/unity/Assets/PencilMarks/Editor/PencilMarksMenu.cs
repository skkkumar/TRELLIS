using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace PencilMarks.EditorTools
{
    public static class PencilMarksMenu
    {
        const string Folder = "Assets/PencilMarks";
        const string MaterialPath = Folder + "/GreyBox.mat";
        const string ScenePath = Folder + "/GreyBox.unity";

        [MenuItem("Pencil Marks/Create grey-box scene")]
        public static void CreateScene()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;

            var material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
            if (!material)
            {
                var shader = Shader.Find("Universal Render Pipeline/Lit");
                if (!shader) shader = Shader.Find("Standard");
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, MaterialPath);
            }

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var film = new GameObject("Pencil Marks").AddComponent<GreyBoxFilm>();
            film.baseMaterial = material;
            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            Debug.Log("Created " + ScenePath + " and made it the only scene in the build. Press Play.");
        }
    }
}

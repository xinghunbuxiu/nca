import unittest
from nca.distributional_meaning_learner import DistributionalMeaningLearner

class DistributionalMeaningLearnerTests(unittest.TestCase):
    def corpus(self):
        return {"a1":"主人养猫","a2":"主人养狗","a3":"我照顾猫","a4":"我照顾狗","a5":"猫需要食物","a6":"狗需要食物","a7":"猫在家里","a8":"狗在家里","a9":"猫喜欢玩耍","a10":"狗喜欢玩耍","b1":"司机驾驶汽车","b2":"汽车行驶很快","b3":"汽车停在车库","b4":"我购买汽车","b5":"汽车需要维修","b6":"汽车耗油"}
    def test_distributional_similarity(self):
        learner=DistributionalMeaningLearner(min_occurrences=3); report=learner.fit(self.corpus(),("猫","狗","汽车"))
        self.assertEqual(report["eligible_count"],3)
        self.assertGreater(learner.similarity("猫","狗")["similarity"],learner.similarity("猫","汽车")["similarity"])
    def test_window_features(self):
        a=DistributionalMeaningLearner(window_radius=1).fit(self.corpus(),("猫","狗","汽车"))
        b=DistributionalMeaningLearner(window_radius=3).fit(self.corpus(),("猫","狗","汽车"))
        self.assertGreater(b["context_feature_count"],a["context_feature_count"])
    def test_occurrence_contexts_form_multiple_groups_without_total_fragmentation(self):
        obs={
            "f1":"我吃苹果","f2":"他吃苹果","f3":"她吃苹果","f4":"我们吃苹果",
            "f5":"苹果很好吃","f6":"买苹果吃","f7":"喜欢吃苹果",
            "t1":"我用苹果手机","t2":"他用苹果手机","t3":"她用苹果手机","t4":"我们用苹果手机",
            "t5":"苹果手机很好用","t6":"购买苹果手机","t7":"喜欢苹果手机",
        }
        learner=DistributionalMeaningLearner(min_occurrences=2,window_radius=3,cluster_threshold=.55)
        report=learner.fit(obs,("苹果",)); result=learner.usage_clusters("苹果")
        groups=result["clusters"]
        assigned=[oid for group in groups for oid in group["occurrence_ids"]]
        self.assertEqual(len(assigned),report["occurrence_counts"]["苹果"])
        self.assertEqual(len(assigned),len(set(assigned)))
        self.assertGreaterEqual(len(groups),2)
        self.assertLess(len(groups),len(assigned))
        # Evaluation labels are used only after fitting; they are never learner inputs.
        fruit={f"f{i}" for i in range(1,8)}; phone={f"t{i}" for i in range(1,8)}
        purity=[]
        for group in groups:
            ids={item.split(":")[0] for item in group["occurrence_ids"]}
            majority=max(len(ids & fruit),len(ids & phone))
            purity.append(majority/len(ids))
        self.assertGreaterEqual(sum(purity)/len(purity),.8)
    def test_unknown(self):
        learner=DistributionalMeaningLearner(); learner.fit(self.corpus(),("猫","狗","汽车"))
        self.assertEqual(learner.similarity("猫","飞机")["status"],"UNKNOWN")
        self.assertEqual(learner.usage_clusters("飞机")["status"],"UNKNOWN")
    def test_neighbors(self):
        learner=DistributionalMeaningLearner(); learner.fit(self.corpus(),("猫","狗","汽车"))
        self.assertEqual(learner.neighbors("猫")["neighbors"][0]["surface"],"狗")
    def test_order_invariant(self):
        c=self.corpus(); a=DistributionalMeaningLearner(); b=DistributionalMeaningLearner()
        a.fit(c,("猫","狗","汽车")); b.fit(dict(reversed(list(c.items()))),("汽车","狗","猫"))
        self.assertAlmostEqual(a.similarity("猫","狗")["similarity"],b.similarity("猫","狗")["similarity"])
    def test_validation(self):
        with self.assertRaises(ValueError): DistributionalMeaningLearner().fit(self.corpus(),("猫","猫"))
        with self.assertRaises(ValueError): DistributionalMeaningLearner(min_occurrences=0)
        with self.assertRaises(ValueError): DistributionalMeaningLearner(window_radius=0)
        with self.assertRaises(ValueError): DistributionalMeaningLearner(cluster_threshold=1.1)
    def test_requires_fit(self):
        with self.assertRaisesRegex(ValueError,"fit"): DistributionalMeaningLearner().similarity("猫","狗")

if __name__=="__main__": unittest.main()
